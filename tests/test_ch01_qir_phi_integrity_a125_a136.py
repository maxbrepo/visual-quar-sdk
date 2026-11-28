"""A125-A136: QIR phi edge integrity, type checking, and runtime isolation."""
import unittest

from frontend.quar.qir.model import QBlock, QFunction, QJump, QPhi, QReturn
from frontend.quar.qir.validation import QIRValidationError, validate_function
from qrvm.qir_program_backend import compile_qir_program
from qrvm.vm import QRVM
from tests.test_ch01_qir_nested_paths_a77_a88 import execute
from tests.test_ch01_qir_phi_edges_a113_a124 import diamond, program, swapping_loop, val


def replace_merge(function, phis):
    """Return a function with replacement merge phi nodes for negative tests."""
    old = function.blocks[-1]
    replacement = QBlock(old.label, old.instructions, old.terminator, phis)
    return QFunction(function.name, function.return_type, function.parameters,
                     function.blocks[:-1] + (replacement,))


class PhiIntegrityTests(unittest.TestCase):
    def assert_invalid(self, function):
        """Require structural or dataflow validation to reject malformed QIR."""
        with self.assertRaises(QIRValidationError):
            validate_function(function)

    def test_a125_duplicate_incoming_edge(self):
        fn = diamond(True, 2, 3)
        self.assert_invalid(replace_merge(fn, (QPhi(val('chosen'), (
            ('left', val('left_value')), ('left', val('left_value')))),)))

    def test_a126_unknown_incoming_edge(self):
        fn = diamond(True, 2, 3)
        self.assert_invalid(replace_merge(fn, (QPhi(val('chosen'), (
            ('left', val('left_value')), ('missing', val('right_value')))),)))

    def test_a127_empty_incoming_edges(self):
        fn = diamond(True, 2, 3)
        self.assert_invalid(replace_merge(fn, (QPhi(val('chosen'), ()),)))

    def test_a128_phi_result_type_mismatch(self):
        fn = diamond(True, 2, 3)
        self.assert_invalid(replace_merge(fn, (QPhi(val('chosen', 'i64'), (
            ('left', val('left_value')), ('right', val('right_value')))),)))

    def test_a129_phi_result_not_defined(self):
        fn = diamond(True, 2, 3)
        self.assert_invalid(replace_merge(fn, (QPhi(val('other'), (
            ('left', val('left_value')), ('right', val('right_value')))),)))

    def test_a130_phi_source_not_defined(self):
        fn = diamond(True, 2, 3)
        self.assert_invalid(replace_merge(fn, (QPhi(val('chosen'), (
            ('left', val('undefined')), ('right', val('right_value')))),)))

    def test_a131_phi_source_wrong_predecessor(self):
        fn = diamond(True, 2, 3)
        self.assert_invalid(replace_merge(fn, (QPhi(val('chosen'), (
            ('left', val('right_value')), ('right', val('left_value')))),)))

    def test_a132_duplicate_phi_definition(self):
        fn = diamond(True, 2, 3)
        phi = QPhi(val('chosen'), (('left', val('left_value')), ('right', val('right_value'))))
        self.assert_invalid(replace_merge(fn, (phi, phi)))

    def test_a133_valid_phi_reverse_incoming_order(self):
        fn = diamond(False, 13, 31)
        phi = QPhi(val('chosen'), (('right', val('right_value')), ('left', val('left_value'))))
        modified = replace_merge(fn, (phi,))
        validate_function(modified)
        self.assertEqual(execute(QRVM(), compile_qir_program(program(modified))), '31')

    def test_a134_valid_loop_zero_and_one(self):
        for n, expected in ((0, '11'), (1, '22')):
            with self.subTest(iterations=n):
                fn = swapping_loop(n)
                validate_function(fn)
                self.assertEqual(execute(QRVM(), compile_qir_program(program(fn))), expected)

    def test_a135_compile_is_repeatable(self):
        module = program(diamond(True, 5, 9))
        self.assertEqual(compile_qir_program(module), compile_qir_program(module))

    def test_a136_independent_vm_runs(self):
        compiled = compile_qir_program(program(swapping_loop(5)))
        self.assertEqual(execute(QRVM(), compiled), '22')
        self.assertEqual(execute(QRVM(), compiled), '22')


if __name__ == '__main__':
    unittest.main()
