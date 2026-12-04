#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>

uint64_t array_case_baseline(bool, const uint64_t *, const uint64_t *, uint64_t,
                             uint64_t, uint64_t, uint64_t);
uint64_t array_case_merit(bool, const uint64_t *, const uint64_t *, uint64_t,
                          uint64_t, uint64_t, uint64_t);
uint64_t divide_case_baseline(bool, uint64_t, uint64_t, uint64_t);
uint64_t divide_case_merit(bool, uint64_t, uint64_t, uint64_t);

static uint64_t state = UINT64_C(0xd6e8feb86659fd93);

static uint64_t next_random(void) {
    state ^= state << 13;
    state ^= state >> 7;
    state ^= state << 17;
    return state;
}

int main(void) {
    uint64_t p[32], q[32];
    const uint64_t edges[] = {0, 1, 2, UINT64_MAX, UINT64_MAX / 2,
                              UINT64_C(1) << 63};
    for (unsigned i = 0; i < 32; ++i) {
        p[i] = next_random();
        q[i] = next_random();
    }
    for (unsigned trial = 0; trial < 20000; ++trial) {
        bool cond = (trial & 1) != 0;
        uint64_t i = next_random() % 32, j = next_random() % 32;
        uint64_t a = next_random(), b = next_random();
        if (trial < 72) {
            a = edges[(trial / 2) % 6];
            b = edges[(trial / 12) % 6];
        }
        /* An inactive address may be invalid. Only the selected load may run. */
        const uint64_t *pp = (!cond && (trial & 2)) ? NULL : p;
        const uint64_t *qq = (cond && (trial & 2)) ? NULL : q;
        uint64_t expected = cond ? p[i] * a : q[j] * b;
        uint64_t before = array_case_baseline(cond, pp, qq, i, j, a, b);
        uint64_t after = array_case_merit(cond, pp, qq, i, j, a, b);
        if (before != expected || after != expected) {
            fprintf(stderr, "array mismatch at trial %u\n", trial);
            return EXIT_FAILURE;
        }
        uint64_t numerator = next_random();
        uint64_t divisor = next_random() | 1;
        a = cond ? divisor : 0;
        b = cond ? 0 : divisor;
        expected = numerator / divisor;
        before = divide_case_baseline(cond, numerator, a, b);
        after = divide_case_merit(cond, numerator, a, b);
        if (before != expected || after != expected) {
            fprintf(stderr, "division mismatch at trial %u\n", trial);
            return EXIT_FAILURE;
        }
    }
    puts("PASS: 20000 array and 20000 division differential cases");
    return EXIT_SUCCESS;
}
