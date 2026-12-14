# QxBench: post quantum signature verification on spacecraft processors.
#
#   make test        build the harness self test for every target and the
#                    ML-DSA verify example for the Cortex-M4F, and run them in QEMU
#   make all         build only
#   make mldsa-size  print the flags and the code size of the ML-DSA verify
#                    path, per build
#   make clean
#
# Needs arm-none-eabi-gcc with newlib, riscv64-unknown-elf-gcc with picolibc,
# qemu-system-arm and qemu-system-riscv32. On Ubuntu 22.04 these are the
# packages gcc-arm-none-eabi, libnewlib-arm-none-eabi, gcc-riscv64-unknown-elf,
# picolibc-riscv64-unknown-elf, qemu-system-arm and qemu-system-misc.
# Add BENCH_CYCLES=1 when building for a real board to read the cycle counter.
# The ML-DSA example also needs git and, on the first build, network access:
# it fetches mldsa-native at a pinned commit into $(OUT).

OUT    := build
CFLAGS := -Os -g -std=c11 -Wall -Wextra -Werror -ffunction-sections -fdata-sections -Iharness
ifeq ($(BENCH_CYCLES),1)
CFLAGS += -DBENCH_CYCLES
endif

CM4_CC   := arm-none-eabi-gcc
CM4_ARCH := -mcpu=cortex-m4 -mthumb -mfloat-abi=hard -mfpu=fpv4-sp-d16
CM4_LD   := -T targets/cortex-m4f/mps2-an386.ld -nostartfiles --specs=nano.specs --specs=rdimon.specs -Wl,--gc-sections
CM4_RUN  := qemu-system-arm -machine mps2-an386 -nographic -semihosting-config enable=on,target=native -kernel

RV_CC    := riscv64-unknown-elf-gcc
RV_ARCH  := -march=rv32imac -mabi=ilp32 -mcmodel=medany
RV_SPECS := --specs=/usr/lib/picolibc/riscv64-unknown-elf/picolibc.specs
RV_LD    := --oslib=semihost -Wl,--gc-sections -Wl,--wrap=main \
            -Wl,--defsym=__flash=0x80000000 -Wl,--defsym=__flash_size=0x00400000 \
            -Wl,--defsym=__ram=0x80400000 -Wl,--defsym=__ram_size=0x03c00000 -Wl,--defsym=__stack_size=0x20000
RV_RUN   := qemu-system-riscv32 -machine virt -bios none -nographic -semihosting-config enable=on,target=native -kernel

HARNESS := harness/bench.c

# ML-DSA verification with mldsa-native in portable C (no native backends),
# configured by examples/mldsa_config.h. One library build per parameter set,
# and with MLD_CONFIG_REDUCE_RAM for the -reduce-ram variants. MLDSA_URL can
# name a local clone by absolute path for offline builds; the commit is still
# checked. MLDSA_BENCH_WINDOW is the stack window the harness paints for
# these builds (BENCH_WINDOW in harness/bench.h; the self tests keep its
# 64 KiB default): the ML-DSA-87 default build needs more than 64 KiB.
MLDSA_COMMIT   := c9999d77599a9f0f0281ad745ad59a83f177b22c
MLDSA_URL      := https://github.com/pq-code-package/mldsa-native.git
MLDSA_DIR      := $(OUT)/mldsa-native
MLDSA_STAMP    := $(MLDSA_DIR)/.fetched-$(MLDSA_COMMIT)
MLDSA_VARIANTS := 44 65 87 44-reduce-ram 65-reduce-ram 87-reduce-ram
MLDSA_ELFS     := $(MLDSA_VARIANTS:%=$(OUT)/mldsa_verify-%-cortex-m4f.elf)
MLDSA_OBJS     := $(MLDSA_VARIANTS:%=$(OUT)/mldsa-%-cortex-m4f.o)
MLDSA_BENCH_WINDOW := 131072
MLDSA_BENCH    := -DBENCH_TARGET='"cortex-m4f-qemu-mps2-an386"' -DBENCH_FLOOR=end -DBENCH_WINDOW=$(MLDSA_BENCH_WINDOW)
mldsa_flags = -Iexamples -I$(MLDSA_DIR)/mldsa -DMLD_CONFIG_FILE='"mldsa_config.h"' \
              -DMLD_CONFIG_PARAMETER_SET=$(firstword $(subst -, ,$1)) \
              $(if $(findstring reduce-ram,$1),-DMLD_CONFIG_REDUCE_RAM)
# Every flag a variant's ELF is built with, in order, as make mldsa-size
# prints it for toolchain.flags in results/. The library object takes the
# compile flags without $(MLDSA_BENCH), which it does not use.
mldsa_cflags   = $(CM4_ARCH) $(CFLAGS) $(call mldsa_flags,$1)
mldsa_elf_flags = $(strip $(call mldsa_cflags,$1) $(MLDSA_BENCH) $(CM4_LD))

.PHONY: all test clean mldsa-size
.SECONDARY: $(MLDSA_OBJS)
all: $(OUT)/selftest-cortex-m4f.elf $(OUT)/selftest-rv32.elf $(MLDSA_ELFS)

$(OUT)/selftest-cortex-m4f.elf: examples/selftest.c $(HARNESS) targets/cortex-m4f/startup.c
	@mkdir -p $(OUT)
	$(CM4_CC) $(CM4_ARCH) $(CFLAGS) -DBENCH_TARGET='"cortex-m4f-qemu-mps2-an386"' -DBENCH_FLOOR=end $(CM4_LD) \
		examples/selftest.c $(HARNESS) targets/cortex-m4f/startup.c -o $@

$(OUT)/selftest-rv32.elf: examples/selftest.c $(HARNESS) targets/rv32/finish.c
	@mkdir -p $(OUT)
	$(RV_CC) $(RV_SPECS) $(RV_ARCH) $(CFLAGS) -DBENCH_TARGET='"rv32imac-qemu-virt"' -DBENCH_FLOOR=__heap_start $(RV_LD) \
		examples/selftest.c $(HARNESS) targets/rv32/finish.c -o $@

$(MLDSA_STAMP):
	rm -rf $(MLDSA_DIR)
	git init -q $(MLDSA_DIR)
	git -C $(MLDSA_DIR) fetch -q --depth 1 $(MLDSA_URL) $(MLDSA_COMMIT)
	git -C $(MLDSA_DIR) -c advice.detachedHead=false checkout -q FETCH_HEAD
	test "$$(git -C $(MLDSA_DIR) rev-parse HEAD)" = "$(MLDSA_COMMIT)"
	touch $@

# The whole library as one object (its single compilation unit), so the map
# file shows exactly what of it the verify path keeps.
$(OUT)/mldsa-%-cortex-m4f.o: $(MLDSA_STAMP) examples/mldsa_config.h
	$(CM4_CC) $(call mldsa_cflags,$*) -c $(MLDSA_DIR)/mldsa/mldsa_native.c -o $@

$(OUT)/mldsa_verify-%-cortex-m4f.elf: examples/mldsa_verify.c examples/mldsa_vectors.h examples/mldsa_config.h \
		$(OUT)/mldsa-%-cortex-m4f.o $(HARNESS) targets/cortex-m4f/startup.c
	$(CM4_CC) $(call mldsa_elf_flags,$*) -Wl,-Map=$(@:.elf=.map) \
		examples/mldsa_verify.c $(OUT)/mldsa-$*-cortex-m4f.o $(HARNESS) targets/cortex-m4f/startup.c -o $@

define mldsa_run
	$(CM4_RUN) $(OUT)/mldsa_verify-$1-cortex-m4f.elf 2>&1 | tee $(OUT)/mldsa_verify-$1-cortex-m4f.log
	grep -q "mldsa_verify passed" $(OUT)/mldsa_verify-$1-cortex-m4f.log

endef

test: all
	$(CM4_RUN) $(OUT)/selftest-cortex-m4f.elf 2>&1 | tee $(OUT)/selftest-cortex-m4f.log
	grep -q "selftest passed" $(OUT)/selftest-cortex-m4f.log
	$(RV_RUN) $(OUT)/selftest-rv32.elf 2>&1 | tee $(OUT)/selftest-rv32.log
	grep -q "selftest passed" $(OUT)/selftest-rv32.log
	$(foreach v,$(MLDSA_VARIANTS),$(call mldsa_run,$v))

mldsa-size: $(MLDSA_ELFS)
	@$(foreach v,$(MLDSA_VARIANTS),echo "mldsa_verify-$v-cortex-m4f"; \
		printf 'flags %s\n' '$(subst ','\'',$(call mldsa_elf_flags,$v))'; \
		python3 tools/codesize.py $(OUT)/mldsa_verify-$v-cortex-m4f.map $(OUT)/mldsa-$v-cortex-m4f.o;)

clean:
	rm -rf $(OUT)
