import importlib
import sys
import time
import types
import unittest

"""
Run with
 >  python -m unittest test/test_hub75.py

hub75.py imports the MicroPython modules 'machine' and 'time.sleep_us'.
This test puts a fake 'machine' module into sys.modules that rejects pin
numbers the simulated chip does not have, as MicroPython does with
"ValueError: invalid pin".
"""

ESP32_PINS = set(range(0, 40))
ESP32_S3_PINS = set(range(0, 22)) | set(range(26, 49))  # no GPIO22..25


class FakePin:
    OUT = 1
    valid_numbers = ESP32_PINS

    def __init__(self, number, mode=None):
        if number not in FakePin.valid_numbers:
            raise ValueError("invalid pin")
        self.number = number

    def on(self):
        pass

    def off(self):
        pass

    def value(self, v=None):
        pass


class FakeSoftSPI:
    writes = 0

    def __init__(self, **kwargs):
        pass

    def write(self, data):
        FakeSoftSPI.writes += 1


class FakeFreq:
    allowed = (240000000,)

    def __call__(self, hz=None):
        if hz is not None and hz not in FakeFreq.allowed:
            raise ValueError("frequency can only be either 80Mhz or 160MHz")


fake_machine = types.ModuleType("machine")
fake_machine.Pin = FakePin
fake_machine.SoftSPI = FakeSoftSPI
fake_machine.freq = FakeFreq()
sys.modules["machine"] = fake_machine
time.sleep_us = lambda us: None
time.sleep_ms = lambda ms: None

from src import hub75, matrixdata  # noqa: E402


class TestHub75Spi(unittest.TestCase):

    def tearDown(self):
        FakePin.valid_numbers = ESP32_PINS
        FakeFreq.allowed = (240000000,)

    def make_display(self):
        matrix = matrixdata.MatrixData(32, 64)
        return hub75.Hub75Spi(matrix, hub75.Hub75SpiConfiguration())

    def test_valid_pins_enable_display(self):
        uut = self.make_display()
        self.assertTrue(uut.enabled)
        FakeSoftSPI.writes = 0
        uut.display_data()
        self.assertGreater(FakeSoftSPI.writes, 0)

    def test_missing_pin_disables_display(self):
        FakePin.valid_numbers = ESP32_S3_PINS
        uut = self.make_display()
        self.assertFalse(uut.enabled)
        FakeSoftSPI.writes = 0
        uut.display_data()
        self.assertEqual(FakeSoftSPI.writes, 0)

    def test_import_survives_unsupported_cpu_frequency(self):
        FakeFreq.allowed = (80000000, 160000000)
        importlib.reload(hub75)


if __name__ == '__main__':
    unittest.main()
