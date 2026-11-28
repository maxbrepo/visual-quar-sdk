# Visual Quar SDK Schematics

These diagrams describe the 0.0.6-dev experimental development architecture. Quar Edit is the reference client, but reusable language services belong to the SDK rather than to a mandatory editor.

## 1. Visual Quar Execution and Compilation

```text
+--------------------------+
|     Visual Quar .vq      |
+------------+-------------+
             |
             v
+--------------------------+
|          Lexer           |
+------------+-------------+
             |
             v
+--------------------------+
|          Parser          |
+------------+-------------+
             |
             v
+--------------------------+
|      Semantic Analysis   |
+------------+-------------+
             |
       +-----+-----+
       |           |
       v           v
+-------------+ +------------------+
| QRVM Path   | | C Code Generator |
+------+------+ +--------+---------+
       |                 |
       v                 v
+-------------+ +------------------+
|    QRVM     | |   Generated C    |
+------+------+ +--------+---------+
       |                 |
       v                 v
+-------------+ +------------------+
| Dev / Test  | | Native Compiler  |
+-------------+ +--------+---------+
                         |
                         v
                +------------------+
                | Native Executable|
                +------------------+
```

The frontend now also has IR and QIR-related compilation paths; the diagram above is a simplified conceptual view, not an exhaustive depiction of every compiler stage. QRVM is the reference for many language features, while native backend coverage is tested separately. The second pass over chapters 1–18 is reconciling these paths.

## 2. Canonical Source and Source Projection

```text
+----------------------------+
| Canonical Visual Quar .vq  |
+-------------+--------------+
              |
              v
+----------------------------+
| Source Profile / Normalize |
| UTF-8 + Unicode NFC        |
+-------------+--------------+
              |
              v
+----------------------------+
| Source Projection Service  |
| tooling/source_projection  |
+------+------+--------------+
       |      |       |
       v      v       v
   English  Italiano  Espanol   ... language packs
       |      |       |
       +------+-------+
              |
              v
+----------------------------+
| Non-destructive View       |
| or explicit export result  |
+----------------------------+
```

The projection service does not own the editor and does not silently overwrite the authoritative source.

## 3. Vocabulary Layers

```text
+--------------------------+
| Source Projection        |
+------------+-------------+
             |
   +---------+----------+
   |         |          |
   v         v          v
+------+ +----------+ +----------+
| Core | | Naming   | | Comments |
| words| | Easy     | | Easy     |
+------+ +----------+ +----------+
   |         |          |
   +---------+----------+
             |
             v
+--------------------------+
| EXACT / COMPOSED /       |
| PARTIAL / UNKNOWN        |
+--------------------------+
```

Core language vocabulary is deterministic. Naming Easy and Comments Easy remain experimental and can evolve independently.

## 4. Quar Edit as an SDK Client

```text
+--------------------------------------------------+
|                    Quar Edit                     |
+------------------------+-------------------------+
                         |
       +-----------------+------------------+
       |                 |                  |
       v                 v                  v
+----------------+ +----------------+ +----------------+
| Editor / Tabs  | | Language       | | Preferences /  |
| Files / Folder | | Profiles       | | UI Localization|
+-------+--------+ +-------+--------+ +----------------+
        |                  |
        |                  v
        |          +----------------+
        |          | Build / Compile|
        |          | Run / Interpret|
        |          +-------+--------+
        |                  |
        |                  v
        |          +----------------+
        |          | External       |
        |          | Toolchains     |
        |          +----------------+
        |
        v
+--------------------------+
| Visual Quar Source View  |
| + Syntax Highlighting    |
+------------+-------------+
             |
             v
+--------------------------+
| SDK Source Projection    |
+--------------------------+
```

QEdit keeps the authoritative working source separate from the display projection. Source View is currently limited to Visual Quar `.vq` documents.

## 5. Editor Independence

```text
                 +----------------------+
                 |      Visual Quar SDK        |
                 | Language Services    |
                 +----------+-----------+
                            |
             +--------------+--------------+
             |              |              |
             v              v              v
        +----------+   +----------+   +----------+
        | Quar Edit|   |   Vim    |   |  Geany   |
        | reference|   | possible |   | possible |
        +----------+   +----------+   +----------+
```

The SDK architecture intentionally avoids making Visual Quar dependent on one editor.

## 6. Visual Quar SDK

```text
+--------------------------------------------------+
|                    Visual Quar SDK                      |
+------------------------+-------------------------+
                         |
   +---------------------+---------------------+
   |                     |                     |
   v                     v                     v
+-----------+      +-------------+      +-------------+
| Quar Edit |      | Visual Quar |      | SDK Tooling |
| UI client |      | Language    |      | Projection  |
+-----+-----+      +------+------+      +------+------+ 
      |                   |                    |
      +-------------------+--------------------+
                          |
                          v
                +--------------------+
                | Modular Development|
                | Flow               |
                +--------------------+
```

## 7. QIR Migration and Execution Paths

```text
Visual Quar source (typed / inferred / mixed)
                 |
          Frontend + semantics
                 |
        +--------+---------+
        |                  |
   Legacy IR paths     QIR lowering
        |                  |
        |           QIR validation / SSA
        |                  |
        |          QIR program backend
        |                  |
        +-----> QRVM bytecode + verifier
                           |
                        QRVM

Separate native path: frontend / IR or supported QIR
                      -> C emission -> C compiler
```

QIR is the convergence target, not a claim that all profiles or native paths already share complete coverage. Legacy paths remain present. See `frontend/quar/qir/`, `qrvm/qir_program_backend.py`, `qrvm/bytecode_verifier.py` and `backend/c/`.

## 8. QIR Numeric and Control-Flow Contracts

```text
Semantic types -> QIR typed values and operations
                        |
           Blocks / branches / phi edges
                        |
            Validation and cast checks
                        |
           QRVM instructions + call frames
                        |
           Runtime arithmetic / range checks
```

The development tree includes regression cases for integer and floating-point operations, checked casts, calls, recursion, branches and phi edges. Coverage is operation-specific.

## 9. Native ABI / FFI and External QGF

```text
Visual Quar native declarations / calls
                   |
          QIR / QRVM call path
                   |
       Native signatures and layouts
                   |
         NativeLibrary (ctypes)
                   |
      External C shared libraries
          |                   |
     Test fixtures          SDL3
                              |
                      External QGF use
```

The Python bootstrap uses `qrvm/native_ffi.py`, native layout modules and SDL3 binding helpers under `bindings/`. Floating-point and struct cases have dedicated tests. QGF is external; the generic FFI layer is not an SDL3-specific runtime. Native backend parity is not implied.

## 10. Standard Time Intrinsics

```text
monotonic_ns / monotonic_seconds / sleep_ms
                    |
       Canonical intrinsic signatures
                    |
       Semantic analysis -> QIR operations
                    |
          QRVM bytecode and runtime
```

The signature registry is `frontend/quar/time_intrinsics.py`. These names are builtins only when no source/native function declares them. Native C support is not established by this diagram.

## 11. Kart and Memory Safety Foundations

```text
Kart local package tooling -> module-loading workflow

Source / AST -> ownership and borrow analysis
             -> diagnostics / runtime safety checks
```

Kart and memory-safety infrastructure are experimental foundations. Complete package resolution, lifetime guarantees and native parity are not claimed.
