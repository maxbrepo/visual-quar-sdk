"""A149-A160: QIR module-level signature and native ABI validation."""
import unittest

from frontend.quar.qir.model import QBlock, QFunction, QInstruction, QModule, QReturn, QType, QValue
from frontend.quar.qir.validation import QIRValidationError, validate_module


def value(name, kind='i32'):
    """Return a typed QIR value."""
    return QValue(name, QType(kind))


def function(name='worker', result='void', instructions=(), return_value=None, parameters=()):
    """Return a single-block QIR function for module validation."""
    return QFunction(name, QType(result), parameters,
                     (QBlock('entry', tuple(instructions), QReturn(return_value)),))


class ModuleContractTests(unittest.TestCase):
    def reject(self, module):
        """Assert module validation rejects an invalid declaration or call."""
        with self.assertRaises(QIRValidationError):
            validate_module(module)

    def test_a149_valid_distinct_functions(self):
        validate_module(QModule('m', (function('first'), function('second'))))

    def test_a150_duplicate_function_names(self):
        self.reject(QModule('m', (function('same'), function('same'))))

    def test_a151_empty_module_name(self):
        self.reject(QModule('', (function(),)))

    def test_a152_valid_native_declaration(self):
        validate_module(QModule('m', (function(),), (('native_sum', ('i32', 'u32'), 'i32'),)))

    def test_a153_duplicate_native_declarations(self):
        decl = ('native_sum', ('i32',), 'i32')
        self.reject(QModule('m', (function(),), (decl, decl)))

    def test_a154_native_function_name_collision(self):
        self.reject(QModule('m', (function('native_sum'),), (('native_sum', (), 'void'),)))

    def test_a155_native_void_parameter(self):
        self.reject(QModule('m', (function(),), (('native_sum', ('void',), 'void'),)))

    def test_a156_native_unsupported_parameter(self):
        self.reject(QModule('m', (function(),), (('native_sum', ('i128',), 'void'),)))

    def test_a157_native_invalid_symbol(self):
        self.reject(QModule('m', (function(),), (('invalid-symbol', (), 'void'),)))

    def test_a158_native_call_matching_signature(self):
        arg = value('arg')
        caller = function('caller', instructions=(QInstruction('const', (), arg, 7),
                     QInstruction('native_call_void', (arg,), None, 'native_sink')))
        validate_module(QModule('m', (caller,), (('native_sink', ('i32',), 'void'),)))

    def test_a159_native_call_missing_declaration(self):
        arg = value('arg')
        caller = function('caller', instructions=(QInstruction('const', (), arg, 7),
                     QInstruction('native_call_void', (arg,), None, 'native_sink')))
        self.reject(QModule('m', (caller,)))

    def test_a160_native_call_signature_mismatch(self):
        arg = value('arg')
        caller = function('caller', instructions=(QInstruction('const', (), arg, 7),
                     QInstruction('native_call_void', (arg,), None, 'native_sink')))
        self.reject(QModule('m', (caller,), (('native_sink', ('u32',), 'void'),)))


if __name__ == '__main__':
    unittest.main()
