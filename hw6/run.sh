#!/usr/bin/env bash
set -euo pipefail

cd -- "$(dirname -- "$0")"
llvm_config="${LLVM_CONFIG:-llvm-config}"
if ! command -v "$llvm_config" >/dev/null 2>&1; then
    echo "LLVM development tools are required. Set LLVM_CONFIG to llvm-config-18 or your installed llvm-config." >&2
    exit 1
fi
llvm_bin="$("$llvm_config" --bindir)"
llvm_cmake="$("$llvm_config" --cmakedir)"
build_dir="${BUILD_DIR:-build-ninja}"

cmake -S . -B "$build_dir" -G Ninja \
    -DLLVM_DIR="$llvm_cmake" -DCMAKE_BUILD_TYPE=Release \
    -DCMAKE_C_COMPILER="$llvm_bin/clang" \
    -DCMAKE_CXX_COMPILER="$llvm_bin/clang++"
cmake --build "$build_dir" --parallel 2
plugin="$build_dir/MeritPass.so"
python3 tests/run_tests.py --opt "$llvm_bin/opt" --clang "$llvm_bin/clang" --plugin "$plugin"

if [[ "${1:-}" == "--benchmark" ]]; then
    shift
    python3 tests/benchmark.py --opt "$llvm_bin/opt" --clang "$llvm_bin/clang" --plugin "$plugin" "$@"
fi
