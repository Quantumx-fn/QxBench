/*
 * QxBench harness: measures the peak stack and, on real hardware, the cycles
 * one call takes, and prints each measurement as one JSON line that matches
 * results/schema.json.
 *
 * Stack is measured by painting the free stack below the caller with a known
 * byte, running the call, and finding the deepest byte that changed. That is
 * a property of the compiled code, so QEMU gives the same figure as silicon.
 * Cycles need a real core: build with -DBENCH_CYCLES to read the Cortex-M DWT
 * counter or the RISC-V mcycle counter. Without it the cycle field is null.
 */
#ifndef QXBENCH_H
#define QXBENCH_H

#include <stdint.h>

/* The most stack below the caller that one measurement paints and scans, in
 * bytes. Build with -DBENCH_WINDOW=<bytes> to look deeper. */
#ifndef BENCH_WINDOW
#define BENCH_WINDOW (64u * 1024u)
#endif

typedef void (*bench_fn)(void *arg);

typedef struct {
    const char *name;
    uint32_t stack_bytes; /* deepest stack the call used, in bytes */
    uint32_t cycles;      /* valid only when has_cycles is 1 */
    int has_cycles;
    int saturated; /* 1 when the call used the whole painted window, so
                      stack_bytes is only a lower bound */
} bench_result;

/* Starts the cycle counter where the build enables one. Call once at boot. */
void bench_init(void);

/* Runs fn(arg) once and measures it. */
bench_result bench_run(const char *name, bench_fn fn, void *arg);

/* Prints one result as a JSON line for the given target name. */
void bench_print(const char *target, const bench_result *r);

#endif
