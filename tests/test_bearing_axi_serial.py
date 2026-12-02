import unittest
import struct
from host.bearing_axi_serial import BearingAxiBoard, request, decode, checksum, ProtocolError

class FakeSerial:
    def write(self, packet):
        self.packet=packet
        return len(packet)
    def flush(self): pass
    def read(self, n):
        body=struct.pack('<BBBII', self.packet[1],0,0,0x00017f80,123)
        return b'\x5a'+body+bytes([checksum(body)])

class TransportTest(unittest.TestCase):
    def test_request(self):
        self.assertEqual(request(1,0x24,15,0x405), bytes.fromhex('a501240f05040000000000002b'))
    def test_infer(self):
        serial=FakeSerial()
        self.assertEqual(BearingAxiBoard(serial).infer([-128,127,0,1,2,3,4,5]), ((-128,127),1,123))
        self.assertEqual(serial.packet[4:12],bytes([128,127,0,1,2,3,4,5]))
    def test_bad_reply(self):
        with self.assertRaises(ProtocolError): decode(bytes(13),3)
