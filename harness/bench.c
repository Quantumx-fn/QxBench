#include "bench.h"

#include <stdio.h>

/* The lowest address the stack may grow into: the end of .bss or the start of
 * the heap, given by the target's linker script (see the Makefile). */
#ifndef BENCH_FLOOR
#error "define BENCH_FLOOR as the linker symbol for the lowest free stack address"
#endif
extern char BENCH_FLOOR[];

#define PAINT 0xA5u
#define GUARD 256u /* left alone below the caller's frame */

#if defined(BENCH_CYCLES) && defined(__arm__)
#define DEMCR (*(volatile uint32_t *)0xE000EDFCu)
#define DWT_CTRL (*(volatile uint32_t *)0xE0001000u)
#define DWT_CYCCNT (*(volatile uint32_t *)0xE0001004u)
#define DWT_LAR (*(volatile uint32_t *)0xE0001FB0u)
static uint32_t cycles_now(void) { return DWT_CYCCNT; }
void bench_init(void) {
    DEMCR |= 1u << 24;     /* enable the trace block */
    DWT_LAR = 0xC5ACCE55u; /* unlock, needed on Cortex-M7 */
    DWT_CYCCNT = 0;
    DWT_CTRL |= 1u;
}
#elif defined(BENCH_CYCLES) && defined(__riscv)
static uint32_t cycles_now(void) {
    uint32_t c;
    __asm__ volatile("csrr %0, mcycle" : "=r"(c));
    return c;
}
void bench_init(void) {}
#else
static uint32_t cycles_now(void) { return 0; }
void bench_init(void) {}
#endif

static uint8_t *paint(void) {
    uint8_t *top = (uint8_t *)__builtin_frame_address(0) - GUARD;
    uint8_t *floor = (uint8_t *)BENCH_FLOOR;
    if (top - floor > (long)BENCH_WINDOW) floor = top - BENCH_WINDOW;
    for (volatile uint8_t *p = floor; p < top; p++) *p = PAINT;
    return floor;
}

bench_result bench_run(const char *name, bench_fn fn, void *arg) {
    bench_result r = {name, 0, 0, 0, 0};
    uint8_t *top = (uint8_t *)__builtin_frame_address(0) - GUARD;
    uint8_t *floor = paint();
    uint32_t start = cycles_now();
    fn(arg);
    uint32_t end = cycles_now();
    uint8_t *p = floor;
    while (p < top && *p == PAINT) p++;
    r.stack_bytes = (uint32_t)(top - p) + GUARD;
    r.saturated = p == floor; /* not one painted byte left untouched */
#ifdef BENCH_CYCLES
    r.cycles = end - start; /* unsigned difference survives one wrap */
    r.has_cycles = 1;
#else
    (void)start;
    (void)end;
#endif
    return r;
}

void bench_print(const char *target, const bench_result *r) {
    if (r->has_cycles)
        printf("{\"target\":\"%s\",\"case\":\"%s\",\"stack_bytes\":%lu,\"cycles\":%lu}\n", target, r->name,
               (unsigned long)r->stack_bytes, (unsigned long)r->cycles);
    else
        printf("{\"target\":\"%s\",\"case\":\"%s\",\"stack_bytes\":%lu,\"cycles\":null}\n", target, r->name,
               (unsigned long)r->stack_bytes);
}
