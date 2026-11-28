"""A101-A112: metamorphic QIR comparison invariants across nested CFG paths."""
import unittest
from frontend.quar.qir.model import QModule
from qrvm.qir_program_backend import compile_qir_program
from qrvm.vm import QRVM
from tests.test_ch01_qir_nested_paths_a77_a88 import nested_module, execute

BITS = (8, 16, 32, 64, 128)


class MetamorphicComparisonTests(unittest.TestCase):
    """Check comparison identities against independently computed Python truth values."""

    def classify(self, kind, a, b, threshold, operator):
        """Return the observed three-way nested CFG classification."""
        module = nested_module(kind, a, b, threshold, operator)
        result = execute(QRVM(), compile_qir_program(module))
        return int(result)

    def assert_relation(self, kind, a, b, threshold, first, second):
        """Verify two logically equivalent comparisons have the same CFG result."""
        left = self.classify(kind, a, b, threshold, first)
        right = self.classify(kind, a, b, threshold, second)
        self.assertEqual(left, right)

    def check_complement(self, kind, a, b, threshold, positive, negative):
        """Check complementary predicates independently at both decision sites."""
        results = (self.classify(kind, a, b, threshold, positive),
                   self.classify(kind, a, b, threshold, negative))
        predicates = {'eq': lambda x,y:x==y, 'ne':lambda x,y:x!=y,
                      'lt':lambda x,y:x<y, 'ge':lambda x,y:x>=y,
                      'le':lambda x,y:x<=y, 'gt':lambda x,y:x>y}
        def expected(op):
            first = predicates[op](a, threshold)
            second = predicates[op](b, threshold)
            return 30 if not first else (10 if second else 20)
        self.assertEqual(results, (expected(positive), expected(negative)))

    def test_a101_signed_eq_ne(self):
        for bits in BITS:
            lo = -(1 << (bits-1))
            with self.subTest(bits=bits):
                self.check_complement(f'i{bits}', lo, lo+1, lo, 'eq', 'ne')

    def test_a102_unsigned_eq_ne(self):
        for bits in BITS:
            hi = (1 << bits)-1
            with self.subTest(bits=bits):
                self.check_complement(f'u{bits}', hi, hi-1, hi, 'eq', 'ne')

    def test_a103_signed_lt_ge(self):
        for bits in BITS:
            lo = -(1 << (bits-1))
            with self.subTest(bits=bits):
                self.check_complement(f'i{bits}', lo, lo+1, lo+1, 'lt', 'ge')

    def test_a104_unsigned_lt_ge(self):
        for bits in BITS:
            hi = (1 << bits)-1
            with self.subTest(bits=bits):
                self.check_complement(f'u{bits}', hi-1, hi, hi, 'lt', 'ge')

    def test_a105_signed_le_gt(self):
        for bits in BITS:
            hi = (1 << (bits-1))-1
            with self.subTest(bits=bits):
                self.check_complement(f'i{bits}', hi, hi-1, hi-1, 'le', 'gt')

    def test_a106_unsigned_le_gt(self):
        for bits in BITS:
            hi = (1 << bits)-1
            with self.subTest(bits=bits):
                self.check_complement(f'u{bits}', hi, hi-1, hi-1, 'le', 'gt')

    def test_a107_signed_zero_boundary(self):
        for bits in BITS:
            with self.subTest(bits=bits):
                self.check_complement(f'i{bits}', -1, 0, 0, 'lt', 'ge')

    def test_a108_unsigned_zero_boundary(self):
        for bits in BITS:
            with self.subTest(bits=bits):
                self.check_complement(f'u{bits}', 0, 1, 0, 'le', 'gt')

    def test_a109_signed_max_boundary(self):
        for bits in BITS:
            hi = (1 << (bits-1))-1
            with self.subTest(bits=bits):
                self.check_complement(f'i{bits}', hi, hi-1, hi, 'eq', 'ne')

    def test_a110_unsigned_max_boundary(self):
        for bits in BITS:
            hi = (1 << bits)-1
            with self.subTest(bits=bits):
                self.check_complement(f'u{bits}', hi, hi-1, hi, 'ge', 'lt')

    def test_a111_repeated_compilation_determinism(self):
        for kind, a, b, limit in (('i128', -(1<<127), 0, -1), ('u128', (1<<128)-1, 0, 1)):
            with self.subTest(kind=kind):
                module = nested_module(kind, a, b, limit, 'ge')
                bytecode = compile_qir_program(module)
                self.assertEqual(bytecode, compile_qir_program(module))
                self.assertEqual(execute(QRVM(), bytecode), execute(QRVM(), bytecode))

    def test_a112_alternating_signed_unsigned_same_vm(self):
        vm = QRVM()
        for _ in range(3):
            for kind, a, b, limit, operator in (
                ('i8', -128, 127, 0, 'lt'),
                ('u128', (1<<128)-1, 0, 1, 'ge'),
                ('i128', -(1<<127), -1, 0, 'le'),
                ('u8', 0, 255, 255, 'eq'),
            ):
                with self.subTest(kind=kind, operator=operator):
                    module = nested_module(kind, a, b, limit, operator)
                    bytecode = compile_qir_program(module)
                    observed = execute(vm, bytecode)
                    self.assertEqual(observed, execute(QRVM(), bytecode))


if __name__ == '__main__':
    unittest.main()
