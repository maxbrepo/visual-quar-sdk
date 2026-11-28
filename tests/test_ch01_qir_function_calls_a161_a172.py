"""A161-A172: exact QIR function-call signature contracts (not runtime lowering)."""
import unittest

from frontend.quar.qir.model import QBlock, QFunction, QInstruction, QModule, QReturn, QType, QValue
from frontend.quar.qir.validation import QIRValidationError, validate_module


def val(name, kind='i32'):
    """Return a named value with its explicit QIR type."""
    return QValue(name, QType(kind))


def fn(name, params=(), result='void', instructions=(), returned=None):
    """Return a minimal valid function containing one entry block."""
    return QFunction(name, QType(result), tuple(params),
                     (QBlock('entry', tuple(instructions), QReturn(returned)),))


def module_for_call(opcode, target='callee', argument_types=(), parameter_types=(),
                    result_type='void', callee_return='void', include_callee=True):
    """Build a caller and optional callee for signature validation."""
    arguments = tuple(val(f'a{i}', kind) for i, kind in enumerate(argument_types))
    setup = tuple(QInstruction('const', (), arg, 1) for arg in arguments)
    result = None if result_type == 'void' else val('out', result_type)
    call = QInstruction(opcode, arguments, result, target)
    caller = fn('caller', result=result_type, instructions=setup + (call,), returned=result)
    params = tuple(val(f'p{i}', kind) for i, kind in enumerate(parameter_types))
    ret = val('r', callee_return) if callee_return != 'void' else None
    body = (QInstruction('const', (), ret, 1),) if ret else ()
    callee = fn('callee', params, callee_return, body, ret)
    return QModule('m', (caller, callee) if include_callee else (caller,))


class FunctionCallContractTests(unittest.TestCase):
    """Check validation of existing QIR call contracts, not execution support."""

    def reject(self, **kwargs):
        """Require validation to reject a malformed call signature."""
        with self.assertRaises(QIRValidationError):
            validate_module(module_for_call(**kwargs))

    def test_a161_valid_void_call_no_arguments(self):
        validate_module(module_for_call('call_void'))

    def test_a162_valid_void_call_one_argument(self):
        validate_module(module_for_call('call_void', argument_types=('i32',), parameter_types=('i32',)))

    def test_a163_valid_value_call(self):
        validate_module(module_for_call('call', result_type='i32', callee_return='i32'))

    def test_a164_valid_value_call_two_arguments(self):
        validate_module(module_for_call('call', argument_types=('i32', 'u32'),
                                        parameter_types=('i32', 'u32'), result_type='i32', callee_return='i32'))

    def test_a165_unknown_function(self):
        self.reject(opcode='call_void', target='missing')

    def test_a166_missing_function_declaration(self):
        self.reject(opcode='call_void', include_callee=False)

    def test_a167_missing_argument(self):
        self.reject(opcode='call_void', parameter_types=('i32',))

    def test_a168_extra_argument(self):
        self.reject(opcode='call_void', argument_types=('i32',))

    def test_a169_argument_type_mismatch(self):
        self.reject(opcode='call_void', argument_types=('u32',), parameter_types=('i32',))

    def test_a170_argument_order_mismatch(self):
        self.reject(opcode='call_void', argument_types=('u32', 'i32'), parameter_types=('i32', 'u32'))

    def test_a171_result_type_mismatch(self):
        self.reject(opcode='call', result_type='u32', callee_return='i32')

    def test_a172_void_call_to_value_function(self):
        self.reject(opcode='call_void', callee_return='i32')


if __name__ == '__main__':
    unittest.main()
