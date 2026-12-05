/*
 * Reset and vector table for the Arm MPS2 AN386 board (Cortex-M4F), as QEMU
 * models it. Copies .data, clears .bss, turns on the FPU, opens the
 * semihosting console and runs main. A real board keeps this file and swaps
 * the linker script for its own memory map.
 */
#include <stdint.h>
#include <stdlib.h>

extern uint32_t _sidata, _sdata, _edata, _sbss, _ebss, _estack;
extern int main(int argc, char **argv);
extern void initialise_monitor_handles(void);
extern void __libc_init_array(void);

void _init(void) {}
void _fini(void) {}

void Reset_Handler(void) {
    uint32_t *src = &_sidata;
    for (uint32_t *dst = &_sdata; dst < &_edata;) *dst++ = *src++;
    for (uint32_t *dst = &_sbss; dst < &_ebss;) *dst++ = 0;
    /* CP10 and CP11 full access: the library is built for the hard float ABI. */
    *(volatile uint32_t *)0xE000ED88u |= 0xFu << 20;
    __asm__ volatile("dsb\n\tisb");
    initialise_monitor_handles();
    __libc_init_array();
    static char name[] = "zqbench";
    static char *argv[] = {name, 0};
    exit(main(1, argv));
}

static void Default_Handler(void) {
    for (;;) {
    }
}

__attribute__((section(".isr_vector"), used)) static void (*const vectors[16])(void) = {
    (void (*)(void))(&_estack), Reset_Handler,   Default_Handler, Default_Handler, Default_Handler, Default_Handler,
    Default_Handler,            Default_Handler, 0,               0,               0,               0,
    Default_Handler,            Default_Handler, 0,               Default_Handler,
};
