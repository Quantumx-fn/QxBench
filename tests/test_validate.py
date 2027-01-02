import json
import pathlib

import pytest

from tools import validate

ROOT = pathlib.Path(__file__).resolve().parents[1]
BASE = {
    "target": "cortex-m4f-qemu-mps2-an386",
    "case": "verify",
    "stack_bytes": 1,
    "cycles": None,
    "algorithm": "ML-DSA-44",
    "implementation": {"source": "https://example.com/repo", "revision": "v1.0.0"},
    "toolchain": {"compiler": "gcc 1", "flags": "-O2"},
}


def record(**overrides):
    value = json.loads(json.dumps(BASE))
    value.update(overrides)
    return value


@pytest.mark.parametrize(
    "change,field",
    [
        ({"stack_bytes": True}, "stack_bytes"),
        ({"code_bytes": "7 KB"}, "code_bytes"),
        ({"code_bytes": -1}, "code_bytes"),
        ({"clock_hz": "64 MHz", "cycles": 1}, "clock_hz"),
        ({"caches": 5}, "caches"),
        ({"toolchain": {"compiler": 5, "flags": ""}}, "compiler"),
        ({"implementation": {"source": "not a url", "revision": "v1"}}, "source"),
        ({"implementation": {"source": "https://example.com/repo", "revision": "main"}}, "revision"),
    ],
)
def test_rejects_invalid_record(change, field):
    messages = validate.problems(record(**change))
    assert any(field in message for message in messages), messages


def test_rejects_cycles_on_qemu():
    messages = validate.problems(record(cycles=1, clock_hz=1))
    assert any("QEMU" in message for message in messages), messages


def test_existing_results_are_valid():
    for path in (ROOT / "results").glob("*.json"):
        if path.name == "schema.json":
            continue
        data = json.loads(path.read_text(encoding="utf-8"))
        for item in data if isinstance(data, list) else [data]:
            assert validate.problems(item) == []