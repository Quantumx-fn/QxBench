#!/usr/bin/env python3
"""
How much of a linked image one object file contributes, from a GNU ld map.

    python3 tools/codesize.py build/mldsa_verify-44-cortex-m4f.map build/mldsa-44-cortex-m4f.o

Sums the input sections of that object the linker kept, after
--gc-sections dropped what nothing calls, by kind: code (.text*), read only
data (.rodata*), initialised data (.data*), zeroed data (.bss*), and debug
information and attributes, which are not loaded. The first line printed
is code_bytes as results/schema.json defines it, the kept .text alone; the
second gives every kind, so .rodata, the rest of the flash the object takes
for itself, is there too. Functions it pulls in from the C library are not
counted.
Standard library only.
"""

import re
import sys

ONE_LINE = re.compile(r"^ (\.\S+)\s+0x([0-9a-fA-F]+)\s+0x([0-9a-fA-F]+)\s+(\S.*?)\s*$")
NAME_ONLY = re.compile(r"^ (\.\S+)\s*$")
CONT = re.compile(r"^\s+0x([0-9a-fA-F]+)\s+0x([0-9a-fA-F]+)\s+(\S.*?)\s*$")
KINDS = (("text", ".text"), ("rodata", ".rodata"), ("data", ".data"), ("bss", ".bss"))
NOT_LOADED = (".debug", ".comment", ".ARM.attributes")


def sections(lines):
    """Yields (input section, size, file) for every section kept in the image."""
    started = False
    pending = None
    for line in lines:
        if not started:
            started = line.startswith("Linker script and memory map")
            continue
        m = ONE_LINE.match(line)
        if m:
            pending = None
            yield m.group(1), int(m.group(3), 16), m.group(4)
            continue
        if pending:
            m = CONT.match(line)
            pending_name, pending = pending, None
            if m:
                yield pending_name, int(m.group(2), 16), m.group(3)
                continue
        m = NAME_ONLY.match(line)
        if m:
            pending = m.group(1)


def kind(name):
    for k, prefix in KINDS:
        if name == prefix or name.startswith(prefix + "."):
            return k
    if name.startswith(NOT_LOADED):
        return "not_loaded"
    return "other"


def main(argv):
    if len(argv) != 2:
        print(__doc__.strip())
        return 2
    path, obj = argv
    with open(path, encoding="utf-8") as f:
        lines = f.read().splitlines()
    totals = {k: 0 for k, _ in KINDS}
    totals["other"] = 0
    totals["not_loaded"] = 0
    found = False
    for name, size, owner in sections(lines):
        if owner == obj:
            found = True
            totals[kind(name)] += size
    if not found:
        print(f"{obj}: not found in {path}")
        return 1
    print(f"code_bytes {totals['text']}")
    print(" ".join(f"{k} {v}" for k, v in totals.items()))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
