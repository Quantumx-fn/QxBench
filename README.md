# QxBench

How much does it cost a spacecraft to check a post quantum signature?

QxBench measures signature verification on the processors satellites fly: code size, RAM, peak stack and, on real boards, cycles. It uses public implementations only, and every number comes with the code, compiler and flags that produced it.

The project, why it exists and how to contribute are explained at **https://zorqa.space/open-source**.

## Run it

```
make test
```

This builds the harness self test for an Arm Cortex-M4F (QEMU `mps2-an386`) and a 32 bit RISC-V (QEMU `virt`) and runs both. Each prints one JSON line per measurement and ends with `selftest passed`.

It also builds and runs ML-DSA verification on the Cortex-M4F with [mldsa-native](https://github.com/pq-code-package/mldsa-native), once per parameter set, each ending with `mldsa_verify passed`. The first build fetches mldsa-native at a pinned commit into `build/`, so it needs `git` and network access.

You need `arm-none-eabi-gcc` with newlib, `riscv64-unknown-elf-gcc` with picolibc, `qemu-system-arm` and `qemu-system-riscv32`. The Makefile lists the Ubuntu packages.

New to the field? Start with the simulator. It needs only Python 3 and shows what each signature scheme costs a satellite pass:

```
python3 sim/passbudget.py
```

## What is here

* `harness/` measures one call: peak stack by stack painting, and cycles from the core's counter when built with `BENCH_CYCLES=1` on a real board.
* `targets/` has the startup code and memory maps for each board.
* `examples/selftest.c` checks the harness on a new target before any other number from it is trusted.
* `examples/mldsa_verify.c` measures ML-DSA verification of a NIST ACVP vector, and the rejection of the same signature with one bit flipped. `make mldsa-size` prints the flash the verify path takes, using `tools/codesize.py`.
* `results/schema.json` is the format results are submitted in, and `tools/validate.py` checks a file against it.
* `sim/passbudget.py` shows how much of a ground station pass signatures take, per scheme and link rate.

## Contributing

The open problems are in the [Issues tab](https://github.com/Quantumx-fn/QxBench/issues):

| # | Problem | Label |
|---|---|---|
| [2](https://github.com/Quantumx-fn/QxBench/issues/2) | LMS verification, stack and code size on the Cortex-M4F | good first issue |
| [3](https://github.com/Quantumx-fn/QxBench/issues/3) | A results table from results/*.json | good first issue |
| [4](https://github.com/Quantumx-fn/QxBench/issues/4) | New target, SPARC LEON3 under QEMU | help wanted |
| [5](https://github.com/Quantumx-fn/QxBench/issues/5) | First cycle counts on a real Cortex-M4F or M7 board | help wanted |
| [6](https://github.com/Quantumx-fn/QxBench/issues/6) | SLH-DSA verification stack on a small core | help wanted |
| [7](https://github.com/Quantumx-fn/QxBench/issues/7) | Simulator, one signed manifest versus one signature per command | good first issue |

The first one, ML-DSA verification on the Cortex-M4F, was solved in [#8](https://github.com/Quantumx-fn/QxBench/pull/8) and its numbers are in `results/`.

Comment on one to take it, or open an issue for a new target or implementation. Every result needs the implementation's repository and commit, the compiler and flags, and for cycles the board, clock and cache state.

QxBench is maintained by the Zorqa team at QuantumX. Apache License 2.0.
