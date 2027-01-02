# QxBench: post quantum signature verification on spacecraft processors.
#
#   make test        build the harness self test for every target and the
#                    ML-DSA verify examples for both targets and the LMS
#                    verify examples for the Cortex-M4F, and run them in QEMU
#   make all         build only
#   make mldsa-size  print the flags and the code size of the ML-DSA verify
#                    path, per build
#   make lms-size    print the flags and the code size of the LMS verify path,
#                    per build
#   make check       run Python tool unit tests; no cross compiler or QEMU
#   make clean
#
# Needs arm-none-eabi-gcc with newlib, riscv64-unknown-elf-gcc with picolibc,
# qemu-system-arm and qemu-system-riscv32. On Ubuntu 22.04 these are the
# packages gcc-arm-none-eabi, libnewlib-arm-none-eabi, gcc-riscv64-unknown-elf,
# picolibc-riscv64-unknown-elf, qemu-system-arm and qemu-system-misc.
# Add BENCH_CYCLES=1 when building for a real board to read the cycle counter.
# The ML-DSA and LMS examples also need git and, on the first build, network
# access: they fetch upstream implementations at pinned commits into $(OUT).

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
MLDSA_RV_ELFS  := $(MLDSA_VARIANTS:%=$(OUT)/mldsa_verify-%-rv32.elf)
MLDSA_RV_OBJS  := $(MLDSA_VARIANTS:%=$(OUT)/mldsa-%-rv32.o)
MLDSA_BENCH_WINDOW := 131072
MLDSA_BENCH    := -DBENCH_TARGET='"cortex-m4f-qemu-mps2-an386"' -DBENCH_FLOOR=end -DBENCH_WINDOW=$(MLDSA_BENCH_WINDOW)
MLDSA_RV_BENCH := -DBENCH_TARGET='"rv32imac-qemu-virt"' -DBENCH_FLOOR=__heap_start -DBENCH_WINDOW=$(MLDSA_BENCH_WINDOW)
mldsa_flags = -Iexamples -I$(MLDSA_DIR)/mldsa -DMLD_CONFIG_FILE='"mldsa_config.h"' \
              -DMLD_CONFIG_PARAMETER_SET=$(firstword $(subst -, ,$1)) \
              $(if $(findstring reduce-ram,$1),-DMLD_CONFIG_REDUCE_RAM)
# Every flag a variant's ELF is built with, in order, as make mldsa-size
# prints it for toolchain.flags in results/. The library object takes the
# compile flags without $(MLDSA_BENCH), which it does not use.
mldsa_cflags   = $(CM4_ARCH) $(CFLAGS) $(call mldsa_flags,$1)
mldsa_elf_flags = $(strip $(call mldsa_cflags,$1) $(MLDSA_BENCH) $(CM4_LD))
mldsa_rv_cflags   = $(RV_SPECS) $(RV_ARCH) $(CFLAGS) $(call mldsa_flags,$1)
mldsa_rv_elf_flags = $(strip $(call mldsa_rv_cflags,$1) $(MLDSA_RV_BENCH) $(RV_LD))

# LMS verification with Cisco hash-sigs (RFC 8554), built for verification
# only with its built-in pure C SHA-256 (USE_OPENSSL=0 in sha256.h).
# LMS_URL can name a local clone by absolute path for offline builds; the
# commit is still checked.
LMS_COMMIT   := 77688282cbfc0070f5355efeae8d2ea2f57b9168
LMS_URL      := https://github.com/cisco/hash-sigs.git
LMS_DIR      := $(OUT)/hash-sigs
LMS_STAMP    := $(LMS_DIR)/.fetched-$(LMS_COMMIT)
LMS_SRCS     := lm_verify.c lm_common.c lm_ots_verify.c lm_ots_common.c \
                hash.c sha256.c endian.c hss_zeroize.c
LMS_OBJS     := $(LMS_SRCS:%.c=$(OUT)/lms-%.o)
LMS_LIB      := $(OUT)/lms-cortex-m4f.o
LMS_VARIANTS := h10-w8 h10-w4
LMS_ELFS     := $(LMS_VARIANTS:%=$(OUT)/lms_verify-%-cortex-m4f.elf)
LMS_BENCH    := -DBENCH_TARGET='"cortex-m4f-qemu-mps2-an386"' -DBENCH_FLOOR=end
lms_w         = $(patsubst h10-w%,%,$1)
lms_lib_cflags = $(CM4_ARCH) $(CFLAGS) -Wno-sign-compare -I$(LMS_DIR)
lms_cflags    = $(CM4_ARCH) $(CFLAGS) -Iexamples -I$(LMS_DIR) -DLMS_OTS_W=$(call lms_w,$1)
lms_elf_flags = $(strip $(call lms_cflags,$1) $(LMS_BENCH) $(CM4_LD))

.PHONY: all test check clean mldsa-size lms-size
.SECONDARY: $(MLDSA_OBJS) $(MLDSA_RV_OBJS) $(LMS_OBJS) $(LMS_LIB)
all: $(OUT)/selftest-cortex-m4f.elf $(OUT)/selftest-rv32.elf $(MLDSA_ELFS) $(MLDSA_RV_ELFS) $(LMS_ELFS)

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

$(OUT)/mldsa-%-rv32.o: $(MLDSA_STAMP) examples/mldsa_config.h
	$(RV_CC) $(call mldsa_rv_cflags,$*) -c $(MLDSA_DIR)/mldsa/mldsa_native.c -o $@

$(OUT)/mldsa_verify-%-rv32.elf: examples/mldsa_verify.c examples/mldsa_vectors.h examples/mldsa_config.h \
		$(OUT)/mldsa-%-rv32.o $(HARNESS) targets/rv32/finish.c
	$(RV_CC) $(call mldsa_rv_elf_flags,$*) -Wl,-Map=$(@:.elf=.map) \
		examples/mldsa_verify.c $(OUT)/mldsa-$*-rv32.o $(HARNESS) targets/rv32/finish.c -o $@

$(LMS_STAMP):
	rm -rf $(LMS_DIR)
	git init -q $(LMS_DIR)
	git -C $(LMS_DIR) fetch -q --depth 1 $(LMS_URL) $(LMS_COMMIT)
	git -C $(LMS_DIR) -c advice.detachedHead=false checkout -q FETCH_HEAD
	test "$$(git -C $(LMS_DIR) rev-parse HEAD)" = "$(LMS_COMMIT)"
	python3 -c "import pathlib; p = pathlib.Path('$(LMS_DIR)/sha256.h'); s = p.read_text(); assert '#define USE_OPENSSL 1' in s; p.write_text(s.replace('#define USE_OPENSSL 1', '#define USE_OPENSSL 0', 1))"
	touch $@

$(OUT)/lms-%.o: $(LMS_STAMP)
	$(CM4_CC) $(lms_lib_cflags) -c $(LMS_DIR)/$*.c -o $@

# Relocatable link into one object so tools/codesize.py sees the kept
# verification sections of hash-sigs as a single owner after --gc-sections.
$(LMS_LIB): $(LMS_OBJS)
	$(CM4_CC) -nostdlib -r $(LMS_OBJS) -o $@

$(OUT)/lms_verify-%-cortex-m4f.elf: examples/lms_verify.c examples/lms_vectors.h $(LMS_LIB) $(HARNESS) targets/cortex-m4f/startup.c
	$(CM4_CC) $(call lms_elf_flags,$*) -Wl,-Map=$(@:.elf=.map) \
		examples/lms_verify.c $(LMS_LIB) $(HARNESS) targets/cortex-m4f/startup.c -o $@

define mldsa_run
	$3 $(OUT)/mldsa_verify-$1-$2.elf 2>&1 | tee $(OUT)/mldsa_verify-$1-$2.log
	grep -q "mldsa_verify passed" $(OUT)/mldsa_verify-$1-$2.log

endef

define lms_run
	$(CM4_RUN) $(OUT)/lms_verify-$1-cortex-m4f.elf 2>&1 | tee $(OUT)/lms_verify-$1-cortex-m4f.log
	grep -q "lms_verify passed" $(OUT)/lms_verify-$1-cortex-m4f.log

endef

test: all
	$(CM4_RUN) $(OUT)/selftest-cortex-m4f.elf 2>&1 | tee $(OUT)/selftest-cortex-m4f.log
	grep -q "selftest passed" $(OUT)/selftest-cortex-m4f.log
	$(RV_RUN) $(OUT)/selftest-rv32.elf 2>&1 | tee $(OUT)/selftest-rv32.log
	grep -q "selftest passed" $(OUT)/selftest-rv32.log
	$(foreach v,$(MLDSA_VARIANTS),$(call mldsa_run,$v,cortex-m4f,$(CM4_RUN)))
	$(foreach v,$(MLDSA_VARIANTS),$(call mldsa_run,$v,rv32,$(RV_RUN)))
	$(foreach v,$(LMS_VARIANTS),$(call lms_run,$v))

mldsa-size: $(MLDSA_ELFS) $(MLDSA_RV_ELFS)
	@$(foreach v,$(MLDSA_VARIANTS),echo "mldsa_verify-$v-cortex-m4f"; \
		printf 'flags %s\n' '$(subst ','\'',$(call mldsa_elf_flags,$v))'; \
		python3 tools/codesize.py $(OUT)/mldsa_verify-$v-cortex-m4f.map $(OUT)/mldsa-$v-cortex-m4f.o;)

	@$(foreach v,$(MLDSA_VARIANTS),echo "mldsa_verify-$v-rv32"; \
		printf 'flags %s\n' '$(subst ','\'',$(call mldsa_rv_elf_flags,$v))'; \
		python3 tools/codesize.py $(OUT)/mldsa_verify-$v-rv32.map $(OUT)/mldsa-$v-rv32.o;)

lms-size: $(LMS_ELFS)
	@$(foreach v,$(LMS_VARIANTS),echo "lms_verify-$v-cortex-m4f"; \
		printf 'flags %s\n' '$(subst ','\'',$(call lms_elf_flags,$v))'; \
		python3 tools/codesize.py $(OUT)/lms_verify-$v-cortex-m4f.map $(LMS_LIB);)

check:
	python3 -B -m unittest discover -s tests/python_tools -v

clean:
	rm -rf $(OUT)
