#!/usr/bin/env python3
"""
Checks result files against results/schema.json before a pull request.

    python3 tools/validate.py results/*.json

Covers every schema field's type and range, plus the QEMU cycle and
implementation source/revision rules. Standard library only.
"""

import json
import pathlib
import sys
import urllib.parse

SCHEMA_PATH = pathlib.Path(__file__).resolve().parent.parent / "results" / "schema.json"
SCHEMA = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
PROPS = SCHEMA["properties"]
REQUIRED = SCHEMA["required"]
ALGORITHMS = set(PROPS["algorithm"]["enum"])
BUILDS = set(PROPS["build"]["enum"])
BRANCH_REVISIONS = {"main", "master", "head"}


def _is_int(value):
    return isinstance(value, int) and not isinstance(value, bool)


def _check_int_field(out, record, key, *, minimum=None):
    if key not in record:
        return
    value = record[key]
    if value is None:
        return
    if not _is_int(value):
        out.append(f"{key} must be a whole number or null")
    elif minimum is not None and value < minimum:
        out.append(f"{key} must be at least {minimum}")


def _check_text_field(out, record, key):
    if key in record and not isinstance(record[key], str):
        out.append(f"{key} must be text")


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
    for key in ("target", "case", "parameters", "notes"):
        _check_text_field(out, r, key)
    _check_int_field(out, r, "stack_bytes", minimum=0)
    _check_int_field(out, r, "cycles", minimum=0)
    _check_int_field(out, r, "clock_hz")
    _check_int_field(out, r, "code_bytes", minimum=0)
    if r.get("cycles") is not None and r.get("clock_hz") is None:
        out.append("cycles need clock_hz")
    if r.get("cycles") is not None and isinstance(r.get("target"), str) and "qemu" in r["target"].lower():
        out.append("cycles must be null for a QEMU target")
    if "algorithm" in r and (not isinstance(r["algorithm"], str) or r["algorithm"] not in ALGORITHMS):
        out.append(f"algorithm {r['algorithm']!r} is not one of the schema's names")
    if "build" in r and (not isinstance(r["build"], str) or r["build"] not in BUILDS):
        out.append(f"build {r['build']!r} is not one of {sorted(BUILDS)}")
    if "caches" in r and r["caches"] is not None and not isinstance(r["caches"], str):
        out.append("caches must be text or null")
    impl = r.get("implementation")
    if not isinstance(impl, dict):
        out.append("implementation must be an object")
    else:
        if not impl.get("source") or not impl.get("revision"):
            out.append("implementation needs source and revision")
        if not isinstance(impl.get("source"), str):
            out.append("implementation source must be text")
        elif not _is_http_url(impl["source"]):
            out.append("implementation source must be an http(s) URL")
        if not isinstance(impl.get("revision"), str):
            out.append("implementation revision must be text")
        elif impl["revision"].strip().lower() in BRANCH_REVISIONS:
            out.append("implementation revision must be a commit or release, not a branch")
    tc = r.get("toolchain")
    if not isinstance(tc, dict):
        out.append("toolchain must be an object")
    else:
        if "compiler" not in tc or "flags" not in tc:
            out.append("toolchain needs compiler and flags")
        if not isinstance(tc.get("compiler"), str):
            out.append("toolchain compiler must be text")
        if not isinstance(tc.get("flags"), str):
            out.append("toolchain flags must be text")
    return out


def _is_http_url(value):
    parsed = urllib.parse.urlparse(value)
    return parsed.scheme in ("http", "https") and bool(parsed.netloc)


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
