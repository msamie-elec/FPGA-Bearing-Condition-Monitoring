import unittest
from host.bearing_axi_serial import verify_firmware, EXPECTED_BUILD, ProtocolError

class Board:
    def __init__(self, value): self.value=value
    def ping(self): pass
    def read(self, addr):
        assert addr == 0x4c
        if self.value is None: raise ProtocolError('unsupported register')
        return self.value

class FirmwareTest(unittest.TestCase):
    def test_current(self): self.assertEqual(verify_firmware(Board(EXPECTED_BUILD)), EXPECTED_BUILD)
    def test_old(self):
        with self.assertRaises(ProtocolError): verify_firmware(Board(None))
    def test_wrong(self):
        with self.assertRaises(ProtocolError): verify_firmware(Board(0x000e0001))
