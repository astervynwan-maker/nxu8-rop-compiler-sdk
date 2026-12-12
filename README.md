# nX-U8 / nX-U16 ROP Compiler & Firmware Extension SDK

🌐 **Live Web Sandbox:** `https://streamlit.app`

A multi-target compiler toolchain, binary firmware patcher, and interactive web sandbox designed for closed-source embedded systems based on **OKI/LAPIS nX-U8/100** and **nX-U16/100** microcontrollers (**Casio fx-580VN X** and **fx-880BTG**).

## System Architecture

The SDK implements a decoupled 4-tier compiler pipeline inspired by LLVM, combining **AST Formula Compilation**, **Dynamic Signature Scanning**, **Self-Healing Firmware Patching**, and an **Interactive Web Sandbox**:

```text
[ High-Level Math Formula ] ──► [ AST Frontend ] ──► [ Hardware-Agnostic IR ]
                                                                │
[ Target Firmware (.bin) ]  ──► [ Dynamic Scanner ] ────────────┤
                                                                ▼
                                           [ Multi-Target ROP & Patch Backend ]
                                              ├──► 20-bit/32-bit ROP Payload (0x00-Free)
                                              ├──► Physical Keystroke Serializer
                                              └──► Trampoline ROM Patcher + Auto-Checksum
```

## Core Modules

1. **AST Formula Compiler (`frontend/formula_compiler.py`)**: Parses mathematical expressions into Abstract Syntax Trees and lowers them into hardware-agnostic IR instructions.
2. **Dynamic Signature Scanner (`core/signature_scanner.py`)**: Scans firmware binaries using wildcard byte-pattern matching (`??`) to locate ROP gadgets and internal floating-point routines across firmware versions.
3. **Grouped Statistics Engine (`apps/grouped_stats.py`)**: Computes mean, mode, median, quartiles (Q₁, Q₂, Q₃), variance, and standard deviation in O(k) time complexity.
4. **Multi-Target ROP & Firmware Patcher (`codegen/`)**:
   - `rop_backend.py`: Packs 20-bit/32-bit segmented pointers (`Segment:Offset`) with strict `0x00` null-byte validation.
   - `keystroke_serializer.py`: Translates binary payloads into step-by-step physical ClassWiz keystrokes.
   - `rom_patcher.py`: Injects trampoline routines into ROM code caves and recalculates 16-bit integrity checksums.
5. **Interactive Web Sandbox (`web_app.py`)**: A web-based simulation environment featuring an LCD display emulator, CPU execution trace, and closed-loop firmware verification.

## Quick Start

```bash
git clone https://github.com
cd nxu8-rop-compiler-sdk
python build.py
python cli_app.py
```

## Project Milestones

- [x] **Phase 1:** 3-tier compiler architecture & Dynamic Binary Signature Scanner.
- [x] **Phase 2:** 16-opcode Intermediate Representation (IR) & AST Formula Frontend.
- [x] **Phase 3:** O(k) Grouped Statistics engine & 20-bit/32-bit Null-Byte-Free ROP Backend.
- [x] **Phase 4:** Trampoline Firmware Patcher with Checksum Self-Healing & Live Web Sandbox (`casio-rop-studio.streamlit.app`).
