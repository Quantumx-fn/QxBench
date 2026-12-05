/*
 * Ends a run on the QEMU virt board through its test device (the SiFive test
 * finisher at 0x100000), so QEMU exits with the program's status. The
 * startup code loops when main returns, so main is wrapped at link time
 * (-Wl,--wrap=main). A real board drops this file and lets main loop or reset.
 */
#include <stdint.h>
#include <stdio.h>

int __real_main(int argc, char **argv);

int __wrap_main(int argc, char **argv) {
    int code = __real_main(argc, argv);
    fflush(stdout);
    volatile uint32_t *finisher = (volatile uint32_t *)0x100000u;
    *finisher = code == 0 ? 0x5555u : ((uint32_t)code << 16) | 0x3333u;
    for (;;) {
    }
}
