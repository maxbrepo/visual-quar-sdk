"""Canonical direct-call signatures for the Visual Quar time library.

These names are builtins only when no source/native function declares them.
Each name is also its QIR opcode; implementations belong to QRVM.
"""
from types import MappingProxyType


TIME_INTRINSICS = MappingProxyType({
    "monotonic_ns": ((), "u64"),
    "monotonic_seconds": ((), "f64"),
    "sleep_ms": (("u32",), "void"),
})
