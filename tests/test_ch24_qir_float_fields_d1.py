"""Verify typed scalar structure fields through the existing QIR SSA path."""
import unittest
from tests import test_ch01_qir_float_storage_a257_a260 as storage
from frontend.quar.ast_nodes import StructDefinition, TypeField, ObjectDeclaration, MemberAssignment, Integer, Double
from frontend.quar.qir.program_lowering import lower_ast_program, QIRProgramLoweringError

class FloatFields(unittest.TestCase):
    def test_mixed_fields(self):
        _, values = storage.FloatStorageTests().run_source(
            'struct Point { i32 id; f32 x; f64 y; } '
            'f32 a = 16777217.0; f64 b = 16777217.0; '
            'Point p = Point(3, a, b); f32 x = p.x; f64 y = p.y; '
            'bool ok = x < a + a;')
        self.assertIn(16777216.0, values.values())
        self.assertIn(16777217.0, values.values())
        self.assertIs(list(values.values())[-1], True)

    def test_assignment_and_branch(self):
        _, values = storage.FloatStorageTests().run_source(
            'struct Point { f32 x; f64 y; } '
            'f32 a = 1.0; f32 b = 16777217.0; f64 c = 16777217.0; '
            'Point p = Point(a, c); if (a < b) { p.x = b; } '
            'bool ok = p.x == b;')
        self.assertIs(list(values.values())[-1], True)

    def test_wrong_field_type(self):
        definition = StructDefinition('S', [TypeField('f32', 'x')])
        with self.assertRaises(QIRProgramLoweringError):
            lower_ast_program([definition, ObjectDeclaration('S', 's', [Integer(1)])])
        with self.assertRaises(QIRProgramLoweringError):
            lower_ast_program([definition, ObjectDeclaration('S', 's', [Double(1.0)]), MemberAssignment('s', 'x', Integer(2))])
