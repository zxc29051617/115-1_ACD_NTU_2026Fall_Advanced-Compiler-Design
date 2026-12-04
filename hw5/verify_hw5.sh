#!/usr/bin/env bash

set -u
set -o pipefail

usage() {
    echo "Usage:"
    echo "  bash verify_hw5.sh <student_id>"
}

if [[ $# -ne 1 ]]; then
    usage
    exit 1
fi

STUDENT_ID="$1"

TESTS_DIR="./tests"
DRIVER="./src/driver.py"

# The same eight programs, in the same order, as the 2025 autograder
TESTS=(
    loop
    self_loop
    while
    factors
    reverse
    pascals_rows
    fizz-buzz
    armstrong
)

# Each test gets the same time budget; a translation that loops forever must
# not hang the whole run
TEST_TIMEOUT=60

print_identity() {
    echo "============================================================"
    echo "ACD HW5 Verification"
    echo "============================================================"
    echo "Student ID        : $STUDENT_ID"
    echo "Timestamp         : $(date -Iseconds)"
    echo "Working directory : $(pwd)"
    echo
}

print_tool_versions() {
    echo "Tool versions:"
    printf '  %-9s : %s\n' "python3" "$(python3 --version 2>&1)"
    printf '  %-9s : %s\n' "lli" "$(lli --version 2>&1 | grep -m1 -i 'version' | sed 's/^ *//')"
    for tool in bril2json brili; do
        if path=$(command -v "$tool" 2>/dev/null); then
            printf '  %-9s : %s\n' "$tool" "$path"
        else
            printf '  %-9s : %s\n' "$tool" "NOT FOUND"
        fi
    done
    echo
}

print_identity
print_tool_versions

if [[ ! -f "$DRIVER" ]]; then
    echo "ERROR: $DRIVER not found. Run this script from the repository root."
    exit 1
fi

total=0
results=()

for i in "${!TESTS[@]}"; do
    name="${TESTS[$i]}"
    num=$((i + 1))
    test_file="$TESTS_DIR/$name.bril"

    echo "---------------- Problem $num: $name.bril ----------------"

    score=0
    if [[ ! -f "$test_file" ]]; then
        echo "ERROR: $test_file not found."
    else
        timeout --foreground "$TEST_TIMEOUT" bash ./run_test_case.sh "$STUDENT_ID" "$test_file"
        status=$?
        if [[ "$status" -eq 0 ]]; then
            score=1
        elif [[ "$status" -eq 124 ]]; then
            echo "Test exceeded the ${TEST_TIMEOUT} second limit."
        fi
    fi

    echo "Problem $num score: $score / 1"
    echo
    total=$((total + score))
    results+=("$(printf '  Problem %d (%-17s) : %d / 1' "$num" "$name.bril" "$score")")
done

echo "============================================================"
echo "Score summary"
printf '%s\n' "${results[@]}"
echo "TOTAL SCORE: $total / ${#TESTS[@]}"
echo "============================================================"

if [[ "$total" -ne "${#TESTS[@]}" ]]; then
    exit 1
fi
