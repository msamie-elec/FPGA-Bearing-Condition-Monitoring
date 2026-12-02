"""Project 4 fixed-length UART transport; independent of legacy NPU protocol."""
import struct
from functools import reduce
from operator import xor

class ProtocolError(RuntimeError):
    pass

def checksum(data):
    return reduce(xor, data, 0)

def request(command, address=0, strobes=0, data0=0, data1=0):
    body = struct.pack('<BBBII', command, address, strobes, data0, data1)
    return b'\xa5' + body + bytes([checksum(body)])

def decode(reply, command):
    if len(reply) != 13 or reply[0] != 0x5a or reply[1] != command or reply[3] != 0 or checksum(reply[1:-1]) != reply[-1]:
        raise ProtocolError('Invalid reply; resynchronize before another request')
    _, status, _, a, b = struct.unpack('<BBBII', reply[1:-1])
    if status:
        raise ProtocolError(f'Board status {status}')
    return a, b

EXPECTED_BUILD = 0x00140001

def verify_firmware(board):
    board.ping()
    try:
        actual = board.read(0x4c)
    except ProtocolError as exc:
        raise ProtocolError('FBCM18 bitstream required: build register unavailable') from exc
    if actual != EXPECTED_BUILD:
        raise ProtocolError(f'Wrong firmware build 0x{actual:08x}; expected 0x{EXPECTED_BUILD:08x}. Program FBCM18 via Vivado.')
    return actual

class BearingAxiBoard:
    def __init__(self, serial):
        self.serial = serial
    def exchange(self, command, **fields):
        packet = request(command, **fields)
        if self.serial.write(packet) != len(packet):
            raise ProtocolError('Incomplete request write')
        self.serial.flush()
        return decode(self.serial.read(13), command)
    def write(self, address, value, strobes=15):
        self.exchange(1, address=address, strobes=strobes, data0=value & 0xffffffff)
    def read(self, address):
        return self.exchange(2, address=address)[0]
    def ping(self):
        if self.exchange(4)[0] != 0x42434d31:
            raise ProtocolError('Wrong board ID')
    def infer(self, features):
        if not 1<=len(features)<=32 or any(not -128<=x<=127 for x in features):
            raise ValueError('Expected 1–32 INT8 features')
        if len(features)==8:
            a,b=struct.unpack('<II',bytes(int(x)&255 for x in features))
            result,cycles=self.exchange(3,data0=a,data1=b)
        else:
            if self.read(0x40)&255 != len(features):
                raise ProtocolError('Feature count differs from FPGA topology')
            raw=bytes(int(x)&255 for x in features).ljust(32,b'\0')
            for i,value in enumerate(struct.unpack('<8I',raw)):
                self.write(0x50+4*i,value)
            self.write(8,2); self.write(8,1)
            import time
            deadline=time.monotonic()+2
            while not self.read(4)&2:
                if time.monotonic()>deadline: raise ProtocolError('Inference timeout')
            result,cycles=self.read(0x18),self.read(0x1c)
        if result >> 24 or result & 0x00fe0000:
            raise ProtocolError('Invalid inference result')
        return (struct.unpack('<bb', (result & 65535).to_bytes(2,'little')), (result >> 16)&1, cycles)
