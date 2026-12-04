# Homework 5: Translating Bril SSA to LLVM IR

## Overview

In this homework, you will implement a translator that converts a Bril program in static single assignment (SSA) form into LLVM intermediate representation (IR).
The goal is to produce a valid LLVM IR program that can be executed using `lli`, and whose output matches that of the original Bril program when executed with `brili`.
You will build upon your SSA construction from Homework 4 and focus on the translation process to LLVM IR.

## Getting Started

1. Clone this repository recursively, and enter it:

```sh
git clone --recursive https://github.com/pipi-bear/NTU-AC-HW5-2026.git
cd NTU-AC-HW5-2026
```

The `bril/` submodule is pinned to the same Bril commit as Homework 1, so you can read the Bril documentation and examples that match the tools you use.

2. Pull the homework image and start a container with the repository mounted:

```sh
docker pull pipibear1015/acd-hw5:2026
docker run -it --rm -v "$PWD":/home/student/hw pipibear1015/acd-hw5:2026
```

The image reproduces the grading environment: ubuntu-22.04 with Python 3.11, LLVM 17 (`lli`), Deno, and the Bril tools `bril2json`, `bril2txt` and `brili` preinstalled.
You do not need to install the Bril tools yourself.
The repository appears inside the container at `/home/student/hw`, which is the working directory of the shell you get.

3. Copy your implementation from Homework 4 into the `src/` directory.
This should include your SSA construction code and any other supporting files you created.
Ensure that your SSA construction code works correctly, as you will build upon it in this assignment.

## Project Structure

```
NTU-AC-HW5-2026/
├── src/
│   ├── driver.py
│   ├── bril.py
│   ├── cfg.py
│   ├── dominance.py
│   ├── ssa_construct.py
│   ├── ssa_to_llvm.py
│   └── [other source files]
├── tests/
│   ├── loop.bril
│   └── [additional test cases]
├── bril/
├── run_test_case.sh
├── verify_hw5.sh
└── README.md
```

## Implementation Tasks

1. LLVM IR Generation (`ssa_to_llvm.py`):
- Implement a translator that takes a Bril program in SSA form and outputs equivalent LLVM IR.
- Ensure that the generated LLVM IR is compatible with LLVM version 17.

## Running and Testing

1. Generate LLVM IR from a Bril Program:
```sh
bril2json < ./tests/[your_test_program].bril | python3 ./src/driver.py > output.ll
```
2. Execute the Original Bril Program:
```sh
bril2json < ./tests/[your_test_program].bril | brili [arguments] > original.out
```
3. Execute the LLVM IR Program:
```sh
lli output.ll [arguments] > transformed.out
```
4. Compare the outputs:
```sh
diff original.out transformed.out
```
The outputs should match exactly if your translation is correct.

To run one test case the way the grader does, pass your student ID and the test file:

```sh
bash run_test_case.sh <student-id> tests/loop.bril
```

A test file whose first line is `# ARGS: ...` takes program arguments.
The script derives these arguments from your student ID, so different students test with different inputs.
The generated files are written to `out/`; they are removed when the test passes and kept when it fails.

## Verifying Your Work

Inside the container, run the verification script with your student ID:

```sh
bash verify_hw5.sh <student-id>
```

The script runs `run_test_case.sh` on the eight programs in `tests/`, with a 60 second limit for each.
Each program is worth 1 point, and the script ends with a per-problem score summary; full marks are `TOTAL SCORE: 8 / 8`.

## Submission

Follow the submission instructions in the homework handout on NTU COOL.
In short, place your `src/` directory in a directory named after your student ID, with the first character in lower case (for example `r14922000`), so that the archive contains `r14922000/src/driver.py`.
Then compress the directory into a zip archive with the same name (for example `r14922000.zip`) and upload the archive to NTU COOL.

Submit only the `src/` directory.
During grading we put your `src/` into a fresh copy of this repository and run `verify_hw5.sh` with your student ID in the same Docker image, so changes outside `src/` have no effect.

## Do and Don't

- You are allowed to modify any part of the starter code within the `src/` directory to suit your approach.
- Make sure you have a solid understanding of LLVM IR and its mapping from Bril IR before starting your implementation.
- Your translator must not depend on files outside `src/`, and must not require Python packages that the homework image does not provide.

## Additional Resources

- [LLVM Language Reference Manual](https://llvm.org/docs/LangRef.html)
- [Bril Language Reference](https://capra.cs.cornell.edu/bril/lang/index.html)
