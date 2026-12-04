# CSIE 5054 — Advanced Compiler Design (NTU, 2026 Fall)

Coursework for Advanced Compiler Design, Graduate Institute of Biomedical
Electronics and Bioinformatics, National Taiwan University.

**Author:** Hsien-Ting Wang (student ID r13945041)

Six assignments, one folder each. HW1–HW5 build on the course's
[Bril](https://capra.cs.cornell.edu/bril/) intermediate language and toolchain
(not vendored here — see each folder's own README/Dockerfile for how to get
it); HW6 is a standalone LLVM pass with no external course dependency.

| | Assignment | What it does |
|---|---|---|
| [`hw1/`](hw1) | Environment setup | Installs and verifies the Bril toolchain |
| [`hw2/`](hw2) | Local value numbering | LVN + dead-code elimination over Bril basic blocks |
| [`hw3/`](hw3) | Written assignment | Problem set (PDF/LaTeX), no code |
| [`hw4/`](hw4) | SSA construction | Dominance analysis and SSA construction for Bril |
| [`hw5/`](hw5) | SSA to LLVM | Lowers SSA-form Bril into LLVM IR |
| [`hw6/`](hw6) | Custom LLVM pass — branch melding | New-PM `FunctionPass` that melds symmetric diamond branches into `select`-based straight-line code, inspired by the MERIT paper (ECOOP 2026) |

## HW6 — Operand-Level Melding of Symmetric LLVM Branches

The flagship assignment: a from-scratch LLVM optimization pass (not calling or
copying any existing pass), with a full correctness argument, 23 correctness
test groups, 40,000 differential test executions, and a statistically
evaluated performance study (bootstrap 95% CIs, 21 paired trials per
configuration) run inside the official course Docker image
(`ghcr.io/ntu-advanced-compiler/acd-hw6:2026`, LLVM/Clang 23.1.6). See
[`hw6/report.pdf`](hw6/report.pdf) for the full write-up and
[`hw6/README.md`](hw6/README.md) for build/test/benchmark instructions.
