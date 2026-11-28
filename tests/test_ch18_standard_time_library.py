"""Standard time library: source/QIR/QRVM contracts, with mocked waits."""
import contextlib
import io
import math
import unittest
from unittest.mock import patch

from main import build_frontend
from frontend.quar.ast_nodes import Boolean, FunctionCall, Integer, Variable, VariableDeclaration
from frontend.quar.errors import SemanticError
from frontend.quar.qir.constant_folding import fold_integer_constants
from frontend.quar.qir.dead_code import eliminate_dead_results
from frontend.quar.qir.model import QBlock, QFunction, QInstruction, QModule, QReturn, QType, QValue
from frontend.quar.qir.operations import QIROperationError, validate_instruction
from frontend.quar.qir.program_lowering import QIRProgramLoweringError, lower_ast_program
from frontend.quar.qir.validation import QIRValidationError
from qrvm.bytecode_format import wrap_legacy_program
from qrvm.bytecode_serialization import dumps_qbc, loads_qbc
from qrvm.bytecode_verifier import BytecodeVerificationError, verify_bytecode
from qrvm.compiler import QRVMCompiler
from qrvm.instructions import OpCode
from qrvm.qir_program_backend import compile_qir_program
from qrvm.vm import QRVM


def compile_source(source):
    ast, _ = build_frontend(source)
    module = lower_ast_program(ast)
    return module, compile_qir_program(module)


def qmodule(instructions):
    return QModule("time_test", (QFunction("__qir_entry", QType("void"), (), (
        QBlock("entry", tuple(instructions), QReturn()),
    )),))


class TimeSourceTests(unittest.TestCase):
    def test_typed_results_and_python_clock_units(self):
        ticks = (1 << 63) + 123  # Must never round through a Python float.
        with patch("qrvm.vm.time.monotonic_ns", return_value=ticks) as ns, \
                patch("qrvm.vm.time.monotonic", return_value=123.25) as seconds:
            module, package = compile_source(
                "u64 ticks = monotonic_ns(); f64 seconds = monotonic_seconds();"
            )
            ns.assert_not_called()
            seconds.assert_not_called()
            operations = module.functions[0].blocks[0].instructions
            self.assertEqual([(op.opcode, op.result.type.name) for op in operations],
                             [("monotonic_ns", "u64"), ("monotonic_seconds", "f64")])
            vm = QRVM()
            vm.run(package)
            values = list(vm.variables.values())
            self.assertEqual(values, [ticks, 123.25])
            self.assertIs(type(values[0]), int)
            self.assertIs(type(values[1]), float)
            self.assertEqual(vm.stack, [])
            ns.assert_called_once_with()
            seconds.assert_called_once_with()

    def test_sleep_literals_and_typed_variable(self):
        for source, delay in [("sleep_ms(0);", 0.0), ("sleep_ms(1250);", 1.25),
                              ("sleep_ms(4294967295);", 4294967.295),
                              ("u32 delay = 15; sleep_ms(delay);", 0.015)]:
            with self.subTest(source=source), patch("qrvm.vm.time.sleep") as sleep:
                module, package = compile_source(source)
                sleep.assert_not_called()
                operation = module.functions[0].blocks[0].instructions[-1]
                self.assertEqual(operation.opcode, "sleep_ms")
                self.assertIsNone(operation.result)
                self.assertEqual(operation.operands[0].type.name, "u32")
                vm = QRVM()
                vm.run(package)
                sleep.assert_called_once_with(delay)
                self.assertEqual(vm.stack, [])

    def test_effect_order_and_elapsed_seconds(self):
        events = []

        def clock_read():
            events.append("clock")
            return 10.0 if len(events) == 1 else 10.025

        with patch("qrvm.vm.time.monotonic", side_effect=clock_read), \
                patch("qrvm.vm.time.sleep", side_effect=lambda value: events.append(value)):
            _, package = compile_source(
                "f64 start = monotonic_seconds(); sleep_ms(25); "
                "f64 stop = monotonic_seconds(); f64 elapsed = stop - start;"
            )
            vm = QRVM()
            vm.run(package)
            self.assertEqual(events, ["clock", 0.025, "clock"])
            self.assertAlmostEqual(list(vm.variables.values())[-1], 0.025)

    def test_clocks_in_function_and_sleep_in_loop(self):
        with patch("qrvm.vm.time.monotonic", return_value=42.5) as clock, \
                patch("qrvm.vm.time.sleep") as sleep:
            _, package = compile_source(
                "f64 read_clock() { return monotonic_seconds(); } "
                "i32 i = 0; while (i < 3) { sleep_ms(0); i = i + 1; } "
                "f64 value = read_clock();"
            )
            vm = QRVM()
            vm.run(package)
            self.assertEqual(sleep.call_count, 3)
            clock.assert_called_once_with()
            self.assertIn(42.5, vm.variables.values())
            self.assertEqual(vm.stack, [])

    def test_unselected_branch_does_not_sleep(self):
        with patch("qrvm.vm.time.sleep") as sleep:
            _, package = compile_source("if (1 > 2) { sleep_ms(1000); }")
            QRVM().run(package)
            sleep.assert_not_called()

    def test_sleep_in_void_function_leaves_stack_empty(self):
        with patch("qrvm.vm.time.sleep") as sleep:
            _, package = compile_source("void pause() { sleep_ms(0); } pause();")
            vm = QRVM()
            vm.run(package)
            sleep.assert_called_once_with(0.0)
            self.assertEqual(vm.stack, [])

    def test_invalid_source_calls(self):
        sources = [
            "monotonic_ns(1);", "monotonic_seconds(1);", "sleep_ms();",
            "sleep_ms(1, 2);", "sleep_ms(-1);", "sleep_ms(4294967296);",
            "sleep_ms(true);", "sleep_ms(1.0);", 'sleep_ms("1");',
            "i32 delay = 1; sleep_ms(delay);", "u64 delay = 1; sleep_ms(delay);",
            "i32 result = sleep_ms(0);", "i32 ticks = monotonic_ns();",
        ]
        for source in sources:
            with self.subTest(source=source):
                with self.assertRaises(SemanticError):
                    build_frontend(source)

    def test_lowering_checks_calls_even_without_semantic_pass(self):
        programs = [
            [FunctionCall("monotonic_ns", [Integer(1)])],
            [FunctionCall("sleep_ms", [])],
            [FunctionCall("sleep_ms", [Boolean(True)])],
            [FunctionCall("sleep_ms", [Integer(-1)])],
            [FunctionCall("sleep_ms", [Integer(1 << 32)])],
            [VariableDeclaration("i32", "delay", Integer(1)),
             FunctionCall("sleep_ms", [Variable("delay")])],
            [VariableDeclaration("i32", "result", FunctionCall("sleep_ms", [Integer(0)]))],
        ]
        for program in programs:
            with self.subTest(program=program), self.assertRaises(QIRProgramLoweringError):
                lower_ast_program(program)

    def test_existing_functions_with_same_names_keep_their_meaning(self):
        for name in ("monotonic_ns", "monotonic_seconds", "sleep_ms"):
            with self.subTest(name=name), patch("qrvm.vm.time.sleep") as sleep, \
                    patch("qrvm.vm.time.monotonic") as seconds, \
                    patch("qrvm.vm.time.monotonic_ns") as ns:
                ast, _ = build_frontend(
                    f"i32 {name}(i32 x) {{ return x + 1; }} i32 result = {name}(6);"
                )
                for package in (compile_qir_program(lower_ast_program(ast)),
                                QRVMCompiler().compile(ast)):
                    vm = QRVM()
                    vm.run(package)
                    self.assertIn(7, vm.variables.values())
                sleep.assert_not_called()
                seconds.assert_not_called()
                ns.assert_not_called()

    def test_existing_program_still_runs_on_both_compilers(self):
        ast, _ = build_frontend("i32 n = 2; print(n + 3);")
        for package in (compile_qir_program(lower_ast_program(ast)),
                        QRVMCompiler().compile(ast)):
            output = io.StringIO()
            with contextlib.redirect_stdout(output):
                QRVM().run(package)
            self.assertEqual(output.getvalue(), "5\n")

    def test_native_declarations_keep_their_explicit_abi(self):
        module, package = compile_source(
            'extern "C" i32 monotonic_ns(i32 x); i32 value = monotonic_ns(7);'
        )
        operations = module.functions[0].blocks[0].instructions
        self.assertEqual(operations[-1].opcode, "native_call")
        self.assertEqual(package["native_declarations"]["monotonic_ns"], (("i32",), "i32"))
        self.assertNotIn(OpCode.MONOTONIC_NS, [op for op, _ in package["instructions"]])


class TimeQIRTests(unittest.TestCase):
    def test_exact_intrinsic_contracts(self):
        delay = QValue("delay", QType("u32"))
        ns = QValue("ns", QType("u64"))
        seconds = QValue("seconds", QType("f64"))
        for operation in (QInstruction("monotonic_ns", (), ns),
                          QInstruction("monotonic_seconds", (), seconds),
                          QInstruction("sleep_ms", (delay,))):
            validate_instruction(operation)

        malformed = [
            QInstruction("monotonic_ns"),
            QInstruction("monotonic_ns", (delay,), ns),
            QInstruction("monotonic_ns", (), ns, 1),
            QInstruction("monotonic_ns", (), seconds),
            QInstruction("monotonic_seconds", (), ns),
            QInstruction("monotonic_seconds", (delay,), seconds),
            QInstruction("monotonic_seconds", (), seconds, "clock"),
            QInstruction("sleep_ms"),
            QInstruction("sleep_ms", (delay, delay)),
            QInstruction("sleep_ms", (delay,), ns),
            QInstruction("sleep_ms", (delay,), None, 0),
        ]
        malformed.extend(QInstruction("sleep_ms", (QValue("bad", QType(kind)),))
                         for kind in ("i32", "u64", "bool", "f64"))
        for operation in malformed:
            with self.subTest(operation=operation), self.assertRaises(QIROperationError):
                validate_instruction(operation)

    def test_backend_rejects_malformed_intrinsic(self):
        module = qmodule([QInstruction("monotonic_ns", (), QValue("bad", QType("f64")))])
        with self.assertRaises(QIRValidationError):
            compile_qir_program(module)

    def test_unused_clock_reads_and_waits_survive_optimizations(self):
        module, _ = compile_source("monotonic_ns(); sleep_ms(0); monotonic_seconds();")
        original = module.functions[0]
        optimized = eliminate_dead_results(fold_integer_constants(original))
        self.assertEqual(optimized.blocks, original.blocks)
        with patch("qrvm.vm.time.monotonic_ns", return_value=123) as ns, \
                patch("qrvm.vm.time.monotonic", return_value=0.5) as seconds, \
                patch("qrvm.vm.time.sleep") as sleep:
            vm = QRVM()
            vm.run(compile_qir_program(QModule("optimized", (optimized,))))
            ns.assert_called_once_with()
            seconds.assert_called_once_with()
            sleep.assert_called_once_with(0.0)
            self.assertEqual(vm.stack, [])

    def test_bytecode_verification_and_qbc_round_trip(self):
        _, package = compile_source("u64 n = monotonic_ns(); sleep_ms(0); monotonic_seconds();")
        envelope = wrap_legacy_program(package)
        self.assertEqual(verify_bytecode(envelope).stack_checked_bodies, 1)
        loaded = loads_qbc(dumps_qbc(envelope, verify=True), verify=True)
        with patch("qrvm.vm.time.monotonic_ns", return_value=123), \
                patch("qrvm.vm.time.monotonic", return_value=0.5), \
                patch("qrvm.vm.time.sleep") as sleep:
            vm = QRVM()
            vm.run(loaded.package)
            self.assertIn(123, vm.variables.values())
            sleep.assert_called_once_with(0.0)
            self.assertEqual(vm.stack, [])

    def test_verifier_rejects_bad_immediates_and_stack_underflow(self):
        for opcode in (OpCode.MONOTONIC_NS, OpCode.MONOTONIC_SECONDS, OpCode.SLEEP_MS):
            with self.subTest(opcode=opcode), self.assertRaises(BytecodeVerificationError):
                verify_bytecode(wrap_legacy_program([(opcode, 1)]))
        with self.assertRaises(BytecodeVerificationError):
            verify_bytecode(wrap_legacy_program([(OpCode.SLEEP_MS, None)]))


class TimeRuntimeTests(unittest.TestCase):
    def test_runtime_rejects_invalid_sleep_values_before_waiting(self):
        for value in (-1, 1 << 32, True, 1.0, "1", None):
            with self.subTest(value=value), patch("qrvm.vm.time.sleep") as sleep:
                # LOAD also exercises values supplied outside the typed compiler.
                with self.assertRaises(RuntimeError):
                    QRVM().execute([(OpCode.LOAD, "delay"), (OpCode.SLEEP_MS, None)],
                                   {"delay": value})
                sleep.assert_not_called()

    def test_runtime_rejects_underflow_and_invalid_immediates(self):
        with patch("qrvm.vm.time.sleep") as sleep:
            with self.assertRaises(RuntimeError):
                QRVM().run([(OpCode.SLEEP_MS, None)])
            for opcode in (OpCode.MONOTONIC_NS, OpCode.MONOTONIC_SECONDS, OpCode.SLEEP_MS):
                with self.subTest(opcode=opcode), self.assertRaises(RuntimeError):
                    QRVM().run([(opcode, 1)])
            sleep.assert_not_called()

    def test_clock_results_are_checked_at_runtime(self):
        for value in (-1, 1 << 64, True, 1.0):
            with self.subTest(value=value), patch("qrvm.vm.time.monotonic_ns", return_value=value):
                with self.assertRaises(RuntimeError):
                    QRVM().run([(OpCode.MONOTONIC_NS, None)])
        for value in (float("nan"), float("inf"), float("-inf"), 1, True):
            with self.subTest(value=value), patch("qrvm.vm.time.monotonic", return_value=value):
                with self.assertRaises(RuntimeError):
                    QRVM().run([(OpCode.MONOTONIC_SECONDS, None)])

    def test_host_sleep_error_is_not_swallowed(self):
        with patch("qrvm.vm.time.sleep", side_effect=OSError("clock unavailable")):
            with self.assertRaisesRegex(OSError, "clock unavailable"):
                QRVM().run([(OpCode.PUSH_INT, 0), (OpCode.SLEEP_MS, None)])

    def test_real_clock_is_monotonic_without_waits(self):
        vm = QRVM()
        vm.run([(OpCode.MONOTONIC_NS, None), (OpCode.MONOTONIC_NS, None),
                (OpCode.MONOTONIC_SECONDS, None), (OpCode.MONOTONIC_SECONDS, None)])
        first_ns, second_ns, first_seconds, second_seconds = vm.stack
        self.assertIs(type(first_ns), int)
        self.assertTrue(0 <= first_ns <= second_ns < 1 << 64)
        self.assertIs(type(first_seconds), float)
        self.assertTrue(math.isfinite(first_seconds) and math.isfinite(second_seconds))
        self.assertLessEqual(first_seconds, second_seconds)


if __name__ == "__main__":
    unittest.main()
