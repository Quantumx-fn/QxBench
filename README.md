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

On Arch Linux the RISC-V compiler and picolibc have other names, so pass them to make.

```
make test RV_CC=riscv64-elf-gcc RV_SPECS=--specs=/usr/riscv64-elf/lib/picolibc.specs
```

New to the field? Start with the simulator. It needs only Python 3 and shows what each signature scheme costs a satellite pass:

```
python3 sim/passbudget.py
```

Add `--manifest` to compare signing every command with signing one manifest of their hashes.

## First results

ML-DSA verification with [mldsa-native](https://github.com/pq-code-package/mldsa-native) v2.1.0 on the Cortex-M4F (QEMU `mps2-an386`, GCC `-Os`), built for verification only. Stack is the peak during one verification, and code is the `.text` the verify path keeps.

| Parameter set | Stack, default | Stack, `MLD_CONFIG_REDUCE_RAM` | Code, default | Code, `MLD_CONFIG_REDUCE_RAM` |
|---|---|---|---|---|
| ML-DSA-44 | 29,980 B | 11,172 B | 7,262 B | 6,772 B |
| ML-DSA-65 | 45,388 B | 12,244 B | 7,370 B | 6,644 B |
| ML-DSA-87 | 74,340 B | 14,564 B | 7,076 B | 6,654 B |

Measured by [sayakdattagupta](https://github.com/sayakdattagupta) in [#8](https://github.com/Quantumx-fn/QxBench/pull/8). The full records, with every flag, are in `results/`. Cycle counts need a real board, which is [issue 5](https://github.com/Quantumx-fn/QxBench/issues/5).

## What is here

* `harness/` measures one call: peak stack by stack painting, and cycles from the core's counter when built with `BENCH_CYCLES=1` on a real board.
* `targets/` has the startup code and memory maps for each board.
* `examples/selftest.c` checks the harness on a new target before any other number from it is trusted.
* `examples/mldsa_verify.c` measures ML-DSA verification of a NIST ACVP vector, and the rejection of the same signature with one bit flipped. `make mldsa-size` prints the flash the verify path takes, using `tools/codesize.py`.
* `results/schema.json` is the format results are submitted in, and `tools/validate.py` checks a file against it.
* `tools/table.py` prints every record in `results/` as one Markdown table.
* `sim/passbudget.py` shows how much of a ground station pass signatures take, per scheme and link rate.

## Contributing

The open problems are in the [Issues tab](https://github.com/Quantumx-fn/QxBench/issues):

| # | Problem | Label |
|---|---|---|
| [2](https://github.com/Quantumx-fn/QxBench/issues/2) | LMS verification, stack and code size on the Cortex-M4F | good first issue |
| [4](https://github.com/Quantumx-fn/QxBench/issues/4) | New target, SPARC LEON3 under QEMU | help wanted |
| [5](https://github.com/Quantumx-fn/QxBench/issues/5) | First cycle counts on a real Cortex-M4F or M7 board | help wanted |
| [6](https://github.com/Quantumx-fn/QxBench/issues/6) | SLH-DSA verification stack on a small core | help wanted |
| [12](https://github.com/Quantumx-fn/QxBench/issues/12) | Ed25519 verification as the classical baseline | good first issue |
| [13](https://github.com/Quantumx-fn/QxBench/issues/13) | ML-DSA verification on RISC-V | good first issue |
| [14](https://github.com/Quantumx-fn/QxBench/issues/14) | New target, Cortex-M7 under QEMU | good first issue |
| [15](https://github.com/Quantumx-fn/QxBench/issues/15) | Unit tests for the Python tools | good first issue |
| [16](https://github.com/Quantumx-fn/QxBench/issues/16) | validate.py accepts records the schema rejects | good first issue |
| [17](https://github.com/Quantumx-fn/QxBench/issues/17) | Script that builds a results file from a run | good first issue |
| [18](https://github.com/Quantumx-fn/QxBench/issues/18) | Record read only data and static RAM | good first issue |
| [19](https://github.com/Quantumx-fn/QxBench/issues/19) | Add FN-DSA and the shorter LMS sets to the simulator | good first issue |
| [20](https://github.com/Quantumx-fn/QxBench/issues/20) | XMSS verification on the Cortex-M4F | help wanted |
| [21](https://github.com/Quantumx-fn/QxBench/issues/21) | ML-DSA with pqm4's Cortex-M4 code | help wanted |
| [22](https://github.com/Quantumx-fn/QxBench/issues/22) | Verify an image too large for RAM | help wanted |
| [23](https://github.com/Quantumx-fn/QxBench/issues/23) | First cycle counts on a real RISC-V board | help wanted |
| [24](https://github.com/Quantumx-fn/QxBench/issues/24) | New target, PowerPC 750 | help wanted |

The first one, ML-DSA verification on the Cortex-M4F, was solved by [sayakdattagupta](https://github.com/sayakdattagupta) in [#8](https://github.com/Quantumx-fn/QxBench/pull/8). Its numbers are under First results. The results table came from [gbalaji1244-beep](https://github.com/gbalaji1244-beep) in [#11](https://github.com/Quantumx-fn/QxBench/pull/11), and the manifest mode from [sankariganesh](https://github.com/sankariganesh) in [#9](https://github.com/Quantumx-fn/QxBench/pull/9).

Comment on one to take it, or open an issue for a new target or implementation. Every result needs the implementation's repository and commit, the compiler and flags, and for cycles the board, clock and cache state.

QxBench is maintained by the Zorqa team at QuantumX. Apache License 2.0.
