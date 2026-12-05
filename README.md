# ZqBench

How much does it cost a spacecraft to check a post quantum signature?

ZqBench measures signature verification on the processors satellites fly: code size, RAM, peak stack and, on real boards, cycles. It uses public implementations only, and every number comes with the code, compiler and flags that produced it.

The project, why it exists and how to contribute are explained at **https://zorqa.space/open-source**.

## Run it

```
make test
```

This builds the harness self test for an Arm Cortex-M4F (QEMU `mps2-an386`) and a 32 bit RISC-V (QEMU `virt`) and runs both. Each prints one JSON line per measurement and ends with `selftest passed`.

You need `arm-none-eabi-gcc` with newlib, `riscv64-unknown-elf-gcc` with picolibc, `qemu-system-arm` and `qemu-system-riscv32`. The Makefile lists the Ubuntu packages.

New to the field? Start with the simulator. It needs only Python 3 and shows what each signature scheme costs a satellite pass:

```
python3 sim/passbudget.py
```

## What is here

* `harness/` measures one call: peak stack by stack painting, and cycles from the core's counter when built with `BENCH_CYCLES=1` on a real board.
* `targets/` has the startup code and memory maps for each board.
* `examples/selftest.c` checks the harness on a new target before any other number from it is trusted.
* `results/schema.json` is the format results are submitted in, and `tools/validate.py` checks a file against it.
* `sim/passbudget.py` shows how much of a ground station pass signatures take, per scheme and link rate.

## Contributing

The open problems are issues labelled `good first issue` and `help wanted`. Comment on one to take it, or open an issue for a new target or implementation. Every result needs the implementation's repository and commit, the compiler and flags, and for cycles the board, clock and cache state.

ZqBench is maintained by the Zorqa team at QuantumX. Apache License 2.0.
