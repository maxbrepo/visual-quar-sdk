"""A173-A184: cross-function and cross-block QIR call signature contracts.

Validation only: these tests do not assert runtime lowering or C code generation.
"""
import unittest
from frontend.quar.qir.model import QBlock, QBranch, QFunction, QInstruction, QJump, QModule, QReturn, QType, QValue
from frontend.quar.qir.validation import QIRValidationError, validate_module


def v(name, kind="i32"):
    """Create a named QIR value of the requested type."""
    return QValue(name, QType(kind))


def f(name, kind="void", params=(), blocks=None):
    """Create a function; by default its entry returns void."""
    if blocks is None:
        blocks = (QBlock("entry", (), QReturn()),)
    return QFunction(name, QType(kind), tuple(params), tuple(blocks))


def call(target, kinds=(), output="void", opcode=None):
    """Build call instruction and defined operands for a QIR caller."""
    args = tuple(v(f"arg{i}", k) for i, k in enumerate(kinds))
    setup = tuple(QInstruction("const", (), arg, 1) for arg in args)
    result = None if output == "void" else v("result", output)
    instruction = QInstruction(opcode or ("call_void" if result is None else "call"), args, result, target)
    return setup + (instruction,), result


def callee(name, kinds=(), result="void"):
    """Create a callee with a matching typed return value when required."""
    params = tuple(v(f"p{i}", k) for i, k in enumerate(kinds))
    returned = None if result == "void" else v("returned", result)
    instructions = () if returned is None else (QInstruction("const", (), returned, 1),)
    return f(name, result, params, (QBlock("entry", instructions, QReturn(returned)),))


def caller(name, target, kinds=(), result="void"):
    """Create a caller that returns its callee result, if any."""
    instructions, returned = call(target, kinds, result)
    return f(name, result, blocks=(QBlock("entry", instructions, QReturn(returned)),))


class InterfunctionContractTests(unittest.TestCase):
    """Exercise module-wide call resolution without claiming execution support."""

    def valid(self, *functions):
        """Require a module with these functions to pass structural validation."""
        validate_module(QModule("m", tuple(functions)))

    def invalid(self, *functions):
        """Require structural validation to reject an invalid module."""
        with self.assertRaises(QIRValidationError):
            validate_module(QModule("m", tuple(functions)))

    def test_a173_forward_reference(self):
        self.valid(caller("main", "later"), callee("later"))

    def test_a174_reverse_declaration_order(self):
        self.valid(callee("earlier"), caller("main", "earlier"))

    def test_a175_two_callers_same_callee(self):
        self.valid(caller("left", "worker"), caller("right", "worker"), callee("worker"))

    def test_a176_chained_calls(self):
        self.valid(caller("first", "second"), caller("second", "third"), callee("third"))

    def test_a177_self_recursive_signature(self):
        param = v("p")
        self.valid(f("self", params=(param,), blocks=(QBlock("entry", (QInstruction("call_void", (param,), None, "self"),), QReturn()),)))

    def test_a178_mutually_recursive_signatures(self):
        self.valid(caller("left", "right"), caller("right", "left"))

    def test_a179_call_in_non_entry_block(self):
        instructions, _ = call("worker")
        blocks = (QBlock("entry", (), QJump("next")), QBlock("next", instructions, QReturn()))
        self.valid(f("main", blocks=blocks), callee("worker"))

    def test_a180_call_in_each_branch(self):
        cond = v("cond", "bool")
        left, _ = call("left_worker")
        right, _ = call("right_worker")
        blocks = (QBlock("entry", (QInstruction("const", (), cond, True),), QBranch(cond, "yes", "no")),
                  QBlock("yes", left, QReturn()), QBlock("no", right, QReturn()))
        self.valid(f("main", blocks=blocks), callee("left_worker"), callee("right_worker"))

    def test_a181_missing_target_in_non_entry_block(self):
        instructions, _ = call("missing")
        blocks = (QBlock("entry", (), QJump("next")), QBlock("next", instructions, QReturn()))
        self.invalid(f("main", blocks=blocks))

    def test_a182_incorrect_second_caller_signature(self):
        self.invalid(caller("good", "worker", ("i32",)), caller("bad", "worker", ("u32",)), callee("worker", ("i32",)))

    def test_a183_mismatched_return_in_chain(self):
        self.invalid(caller("first", "second", result="u32"), callee("second", result="i32"))

    def test_a184_cross_module_duplicate_function_name(self):
        self.invalid(callee("worker"), callee("worker"))


if __name__ == "__main__":
    unittest.main()
