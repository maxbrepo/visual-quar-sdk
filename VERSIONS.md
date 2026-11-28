# Visual Quar SDK Versions

Versions are listed newest first. Component versions and bytecode format versions are independent.

## 0.0.6-dev — November 28, 2026

- Expanded typed QIR/QRVM regression cases: numeric operations, checked casts, control flow, calls, recursion, phi edges and module contracts.
- Extended floating-point ABI/FFI and struct-field cases; added monotonic clock and sleep intrinsics.
- QIR migration, profile parity and native compilation remain incomplete. Release-wide test results are not yet recorded here.

## 0.0.5-dev — November 17, 2026

- Typed/inferred/mixed reconciliation and QIR/QRVM numeric propagation work.
- ABI/FFI and SDL3 integration for external QGF; experimental snapshot.

## 0.0.4-alpha — October 20, 2026

- QRVM-first chapters 1–18 and second-pass Chapter 1 reconciliation; IR/QIR and native backend work.
- Kart 0.0.1 foundations, experimental memory safety and diagnostics.
- Historical reported suite: 1,392 PASS, 0 FAIL, 1 XFAIL and 419 passing subtests; not a guarantee of backend parity.

## 0.0.3-alpha — October 7, 2026

- Typed procedural core through structured types, arrays, Unicode strings and regression tooling.
- Quar Edit 0.0.2, non-destructive Source Projection, Easy Vocabulary and 26 language packs (linguistic validation incomplete).

## 0.0.2-alpha — September 28, 2026

- Quar Edit 0.0.1, language profiles, external toolchains and multilingual UI.
- Independent QRVM and C/native execution paths.

## 0.0.1-alpha — September 17, 2026

- Initial lexer, parser, semantic analysis and typed integer expressions.
- Python QRVM and C transpilation; initial Linux/GCC and Windows/MinGW paths tested.
