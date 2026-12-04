#!/bin/bash
# Usage: bash run_test_case.sh <student_id> <test_file>
#
# Translates one Bril test program to LLVM IR with src/driver.py, runs both the
# original program (brili) and the generated IR (lli), and compares the outputs.
# The generated files are written to out/. They are removed when the test
# passes and kept when it fails, so that you can inspect them.

if [ $# -ne 2 ]; then
  echo "Usage: bash run_test_case.sh <student_id> <test_file>"
  exit 1
fi

# The student ID seeds the program arguments, so lower-case it to get the same
# arguments however it is typed
STUDENT_ID=$(echo -n "$1" | tr '[:upper:]' '[:lower:]')
TEST_FILE="$2"

if [ ! -f "$TEST_FILE" ]; then
  echo "Test file $TEST_FILE not found."
  exit 1
fi

SEED=$(echo -n "$STUDENT_ID" | sha256sum | cut -c1-16)
PYTHON_SEED="${SEED}"

ARGS_LINE=$(head -n 1 "$TEST_FILE")
ARGS=""
NUM_ARGS=0
if echo "$ARGS_LINE" | grep -q '^# ARGS:'; then
  ARGS_SPEC=$(echo "$ARGS_LINE" | sed 's/^# ARGS://')
  NUM_ARGS=$(echo "$ARGS_SPEC" | wc -w)
  ARGS=$(python3 -c "
import random
random.seed(int('$PYTHON_SEED',16))
print(' '.join([str(random.randint(50,300)) for _ in range($NUM_ARGS)]))
")
fi

OUT_DIR="out"
mkdir -p "$OUT_DIR"
BASENAME=$(basename "$TEST_FILE" .bril)
OUTPUT_LL="$OUT_DIR/output_${BASENAME}.ll"
ORIGINAL_OUT="$OUT_DIR/original_${BASENAME}.out"
TRANSFORMED_OUT="$OUT_DIR/transformed_${BASENAME}.out"

if [ -n "$ARGS" ]; then
  echo "Arguments: $ARGS"
fi

# Generate SSA form and translate to LLVM IR
bril2json < "$TEST_FILE" | python3 ./src/driver.py > "$OUTPUT_LL"
if [ $? -ne 0 ]; then
  echo "Error transforming $TEST_FILE to LLVM IR"
  exit 1
fi

# Execute original Bril program
bril2json < "$TEST_FILE" | brili $ARGS > "$ORIGINAL_OUT"
if [ $? -ne 0 ]; then
  echo "Error running original program $TEST_FILE with arguments $ARGS"
  exit 1
fi

# Execute generated LLVM IR program
lli "$OUTPUT_LL" $ARGS > "$TRANSFORMED_OUT"
if [ $? -ne 0 ]; then
  echo "Error running LLVM IR program $OUTPUT_LL with arguments $ARGS"
  exit 1
fi

# Compare outputs
diff "$ORIGINAL_OUT" "$TRANSFORMED_OUT"
if [ $? -ne 0 ]; then
  echo "Outputs do not match for $TEST_FILE (files kept in $OUT_DIR/)"
  exit 1
fi

echo "Test $TEST_FILE passed"

rm -f "$OUTPUT_LL" "$ORIGINAL_OUT" "$TRANSFORMED_OUT"
