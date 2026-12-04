#define _POSIX_C_SOURCE 200809L
#include <inttypes.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>

uint64_t kernel(const uint64_t *, const uint64_t *, const uint8_t *, uint64_t);

static uint64_t random_state = UINT64_C(0x123456789abcdef);

static uint64_t next_random(void) {
    random_state ^= random_state << 13;
    random_state ^= random_state >> 7;
    random_state ^= random_state << 17;
    return random_state;
}

static double seconds(void) {
    struct timespec now;
    if (clock_gettime(CLOCK_MONOTONIC, &now) != 0) {
        perror("clock_gettime");
        exit(EXIT_FAILURE);
    }
    return (double)now.tv_sec + (double)now.tv_nsec * 1e-9;
}

int main(int argc, char **argv) {
    if (argc != 5) {
        fprintf(stderr, "usage: benchmark simple|reverse random|predictable|alternating length repeats\n");
        return EXIT_FAILURE;
    }
    int reverse_mode = strcmp(argv[1], "reverse") == 0;
    if (!reverse_mode && strcmp(argv[1], "simple") != 0) {
        fprintf(stderr, "invalid case\n");
        return EXIT_FAILURE;
    }
    size_t n = (size_t)strtoull(argv[3], NULL, 10);
    size_t repeats = (size_t)strtoull(argv[4], NULL, 10);
    if (!n || !repeats || n > SIZE_MAX / sizeof(uint64_t)) {
        fprintf(stderr, "invalid length or repeats\n");
        return EXIT_FAILURE;
    }
    int random_mode = strcmp(argv[2], "random") == 0;
    int alternating_mode = strcmp(argv[2], "alternating") == 0;
    if (!random_mode && !alternating_mode && strcmp(argv[2], "predictable") != 0) {
        fprintf(stderr, "invalid distribution\n");
        return EXIT_FAILURE;
    }
    uint64_t *p = malloc(n * sizeof(*p));
    uint64_t *q = malloc(n * sizeof(*q));
    uint8_t *choices = malloc(n);
    if (!p || !q || !choices) {
        fprintf(stderr, "allocation failed\n");
        free(p); free(q); free(choices);
        return EXIT_FAILURE;
    }
    for (size_t i = 0; i < n; ++i) {
        p[i] = next_random();
        q[i] = next_random();
    }
    uint64_t expected = 0;
    for (size_t i = 0; i < n; ++i) {
        choices[i] = random_mode ? (uint8_t)(next_random() & 1)
                                 : alternating_mode ? (uint8_t)(i & 1) : 1;
        size_t j = reverse_mode ? n - 1 - i : i;
        expected += choices[i] ? p[i] * 3 : q[j] * 5;
    }
    /* Warm caches and check the kernel against independent C computation. */
    if (kernel(p, q, choices, n) != expected || kernel(p, q, choices, 0) != 0) {
        fprintf(stderr, "kernel correctness check failed\n");
        free(p); free(q); free(choices);
        return EXIT_FAILURE;
    }
    uint64_t checksum = 0;
    double start = seconds();
    for (size_t repeat = 0; repeat < repeats; ++repeat) {
        checksum += kernel(p, q, choices, n);
    }
    double elapsed = seconds() - start;
    if (checksum != expected * repeats) {
        fprintf(stderr, "timed kernel checksum mismatch\n");
        free(p); free(q); free(choices);
        return EXIT_FAILURE;
    }
    printf("{\"seconds\":%.9f,\"checksum\":\"%" PRIu64 "\"}\n", elapsed, checksum);
    free(p); free(q); free(choices);
    return EXIT_SUCCESS;
}
