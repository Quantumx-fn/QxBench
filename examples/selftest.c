/*
 * Checks the harness itself on a target: calls that use a known amount of
 * stack must be measured at least that deep and not much deeper. Run it on
 * every new target before trusting any other number from it.
 */
#include <stdio.h>
#include <string.h>

#include "bench.h"

#ifndef BENCH_TARGET
#define BENCH_TARGET "unknown"
#endif

static void use_stack(void *arg) {
    unsigned n = *(unsigned *)arg;
    volatile unsigned char buf[16384];
    /* The array starts at its deepest address, so touch it from the top: only
     * the n bytes nearest the caller are used. */
    for (unsigned i = 0; i < n && i < sizeof buf; i++) buf[sizeof buf - 1 - i] = (unsigned char)i;
    __asm__ volatile("" ::"r"(buf) : "memory");
}

static void recurse(unsigned depth) {
    volatile unsigned char frame[64];
    frame[0] = (unsigned char)depth;
    if (depth > 0) recurse(depth - 1);
    __asm__ volatile("" ::"r"(frame) : "memory");
}

static void use_recursion(void *arg) { recurse(*(unsigned *)arg); }

int main(int argc, char **argv) {
    (void)argc;
    (void)argv;
    int ok = 1;
    bench_init();

    static const unsigned sizes[] = {1024, 4096, 12000};
    for (unsigned i = 0; i < sizeof sizes / sizeof sizes[0]; i++) {
        char name[32];
        snprintf(name, sizeof name, "touch %u bytes", sizes[i]);
        unsigned n = sizes[i];
        bench_result r = bench_run(name, use_stack, &n);
        bench_print(BENCH_TARGET, &r);
        /* At least the bytes touched; the frame and the call add a little. */
        if (r.stack_bytes < n || r.stack_bytes > n + 1024) ok = 0;
    }

    unsigned depth = 100;
    bench_result r = bench_run("recursion 100 deep", use_recursion, &depth);
    bench_print(BENCH_TARGET, &r);
    if (r.stack_bytes < 100u * 64u) ok = 0;

    printf("%s\n", ok ? "selftest passed" : "selftest FAILED");
    return ok ? 0 : 1;
}
