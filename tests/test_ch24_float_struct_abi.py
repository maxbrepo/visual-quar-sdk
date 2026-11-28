"""Check mixed floating structure ABI using the existing native bridge."""
from tests import test_ch24_18_struct_calls as base
from qrvm.native_ffi import NativeLibrary, NativeSignature, NativeStructValue
from qrvm.native_struct_layout import NativeStructLayout


class FloatStructTests(base.StructCallsTests):
    layout = NativeStructLayout('QGFFloatPoint', (('tag', 'i32'), ('x', 'f32'), ('y', 'f64')))

    def test_mixed_layout(self):
        bridge = NativeLibrary(self.library_path)
        description = self.layout.describe()
        for key in ('size', 'alignment'):
            self.assertEqual(description[key], bridge.call(NativeSignature('qgf_float_point_' + key, (), 'u64')))
        for name, offset in description['offsets'].items():
            self.assertEqual(offset, bridge.call(NativeSignature('qgf_float_point_' + name + '_offset', (), 'u64')))

    def test_mixed_by_value(self):
        bridge = NativeLibrary(self.library_path)
        point = bridge.call(NativeSignature('qgf_make_float_point', ('i32', 'f32', 'f64'), self.layout), 3, 16777217.0, 0.125)
        self.assertEqual(point, NativeStructValue(self.layout, (3, 16777216.0, 0.125)))
        self.assertEqual(bridge.call(NativeSignature('qgf_float_point_sum', (self.layout,), 'f64'), point), 16777219.125)

    def test_mixed_output_pointer(self):
        status, point = NativeLibrary(self.library_path).call_struct_out('qgf_fill_float_point', self.layout)
        self.assertEqual(status, 0)
        self.assertEqual(point, NativeStructValue(self.layout, (3, 16777216.0, 0.125)))
