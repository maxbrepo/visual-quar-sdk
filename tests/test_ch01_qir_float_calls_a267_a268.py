"""Exercise floating point values across ordinary QIR call frames."""
import unittest
from tests import test_ch01_qir_float_storage_a257_a260 as storage

class FloatCallTests(unittest.TestCase):
    def test_a267_f32(self):
        module, values = storage.FloatStorageTests().run_source('f32 twice(f32 x) { return x + x; } f32 relay(f32 x) { return twice(x); } f32 x = 16777217.0; f32 y = relay(x);')
        self.assertEqual(list(values.values())[-1], 33554432.0)
        for function in module.functions[1:]: self.assertEqual(function.parameters[0].type.name, 'f32')

    def test_a268_f64(self):
        module, values = storage.FloatStorageTests().run_source('f64 twice(f64 x) { return x + x; } f64 relay(f64 x) { return twice(x); } f64 x = 16777217.0; y = relay(x);')
        self.assertEqual(list(values.values())[-1], 33554434.0)
        for function in module.functions[1:]: self.assertEqual(function.parameters[0].type.name, 'f64')
