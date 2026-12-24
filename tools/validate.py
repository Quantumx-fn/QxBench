#!/usr/bin/env python3
"""
Checks result files against results/schema.json before a pull request.

    python3 tools/validate.py results/*.json

Covers the required fields, their types, the algorithm and build names and
the rule that cycles need a clock. Standard library only.
"""

import json
import pathlib
import sys

SCHEMA_PATH = pathlib.Path(__file__).resolve().parent.parent / "results" / "schema.json"
SCHEMA = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
PROPS = SCHEMA["properties"]
REQUIRED = SCHEMA["required"]
ALGORITHMS = set(PROPS["algorithm"]["enum"])
BUILDS = set(PROPS["build"]["enum"])


def problems(r):
    out = []
    if not isinstance(r, dict):
        return ["a record must be a JSON object"]
    for key in REQUIRED:
        if key not in r:
            out.append(f"missing {key}")
    for key in r:
        if key not in PROPS:
            out.append(f"unknown field {key}")
    for key in ("target", "case", "parameters"):
        if key in r and not isinstance(r[key], str):
            out.append(f"{key} must be text")
    if "stack_bytes" in r and not (isinstance(r["stack_bytes"], int) and r["stack_bytes"] >= 0):
        out.append("stack_bytes must be a whole number of bytes")
    if r.get("cycles") is not None:
        if not (isinstance(r["cycles"], int) and r["cycles"] >= 0):
            out.append("cycles must be a whole number or null")
        if not r.get("clock_hz"):
            out.append("cycles need clock_hz")
    if "algorithm" in r and (not isinstance(r["algorithm"], str) or r["algorithm"] not in ALGORITHMS):
        out.append(f"algorithm {r['algorithm']!r} is not one of the schema's names")
    if "build" in r and (not isinstance(r["build"], str) or r["build"] not in BUILDS):
        out.append(f"build {r['build']!r} is not one of {sorted(BUILDS)}")
    impl = r.get("implementation", {})
    if not isinstance(impl, dict) or not impl.get("source") or not impl.get("revision"):
        out.append("implementation needs source and revision")
    elif not isinstance(impl["source"], str) or not isinstance(impl["revision"], str):
        out.append("implementation source and revision must be text")
    tc = r.get("toolchain", {})
    if not isinstance(tc, dict) or not tc.get("compiler") or "flags" not in tc:
        out.append("toolchain needs compiler and flags")
    return out


def main(paths):
    if not paths:
        print(__doc__.strip())
        return 2
    bad = 0
    for p in paths:
        if pathlib.Path(p).resolve() == SCHEMA_PATH:
            continue
        try:
            data = json.loads(pathlib.Path(p).read_text(encoding="utf-8"))
        except (OSError, ValueError, RecursionError) as e:
            print(f"{p}: cannot read: {e}")
            bad += 1
            continue
        records = data if isinstance(data, list) else [data]
        for i, r in enumerate(records):
            for msg in problems(r):
                print(f"{p} record {i}: {msg}")
                bad += 1
    print("all records valid" if bad == 0 else f"{bad} problems")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
