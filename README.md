# nX-U8 / nX-U16 ROP Compiler & Firmware Extension SDK

[![SDK Unit Tests](https://github.com)](https://github.com)
![Architecture](https://shields.io)
![Language](https://shields.io)

A multi-target compiler toolchain and dynamic binary analysis SDK designed for closed-source embedded systems based on **OKI/LAPIS nX-U8/100** and **nX-U16/100** microcontrollers (specifically **Casio fx-580VN X** and **fx-880BTG**).

## System Architecture

The SDK follows a decoupled 3-tier compiler architecture inspired by LLVM, combining **Dynamic Signature Scanning** with an **Intermediate Representation (IR)** layer:

```text
[ High-Level Math / DSL ] 
           │
           ▼
[ Compiler Frontend (AST) ] ──► [ Simple IR (18 Opcodes) ]
                                           │
[ Target Firmware (.bin) ] ──► [ Dynamic Signature Scanner ] ──► [ Target Cache (.json) ]
                                           │
                                           ▼
                         [ Multi-Target ROP / Patch Backend ]
                                 ├──► ROP Payload & Keystroke Serializer (Hardware)
                                 └──► Extended ROM Binary Patch (CasioEmu)
```

## Core Modules

1. **Dynamic Signature Scanner (`core/signature_scanner.py`)**: Scans firmware binaries using wildcard byte-pattern matching (`??`) to automatically locate ROP gadgets and internal floating-point library routines across different firmware revisions.
2. **Intermediate Representation (`core/ir_spec.py`)**: A hardware-agnostic instruction set supporting memory allocation, array indexing, floating-point arithmetic, and conditional branching.
3. **Grouped Statistics Engine (`apps/grouped_stats.py`)**: An applied mathematical module calculating mean, mode, median, quartiles ($Q_1, Q_2, Q_3$), and variance for grouped frequency distributions in $O(k)$ time complexity.

## Roadmap

- [x] **Phase 1:** System architecture design & Dynamic Signature Scanner implementation.
- [ ] **Phase 2:** 18-opcode Intermediate Representation (IR) specification & virtual stack allocator.
- [ ] **Phase 3:** Grouped Statistics algorithm implementation & unit testing.
- [ ] **Phase 4:** Keystroke serializer for physical hardware & ROM patcher for emulator integration.
