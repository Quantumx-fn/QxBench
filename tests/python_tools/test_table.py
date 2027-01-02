"""Exercise the results-table CLI with isolated, synthetic result files."""

import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
HEADER = "| Algorithm | Parameters | Target | Case | Build | Stack (bytes) | Cycles | Clock (Hz) | Implementation | Commit |"
DIVIDER = "|---|---|---|---|---|---:|---:|---:|---|---|"


def record(**overrides):
    result = {
        "algorithm": "Ed25519",
        "target": "example-board",
        "case": "verify",
        "stack_bytes": 12,
        "cycles": None,
        "implementation": {
            "source": "https://example.com/example.git",
            "revision": "v1.0",
        },
        "toolchain": {"compiler": "example 1", "flags": "-Os"},
    }
    result.update(overrides)
    return result


class TableTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        root = Path(directory.name)
        self.results = root / "results"
        self.results.mkdir()
        tools = root / "tools"
        tools.mkdir()
        for name in ("table.py", "validate.py"):
            shutil.copyfile(ROOT / "tools" / name, tools / name)
        shutil.copyfile(ROOT / "results" / "schema.json", self.results / "schema.json")
        self.script = tools / "table.py"

    def write(self, name, data):
        (self.results / name).write_text(json.dumps(data), encoding="utf-8")

    def run_table(self):
        result = subprocess.run(
            [sys.executable, "-B", str(self.script)],
            capture_output=True, text=True, check=True,
        )
        return result.stdout.splitlines(), result.stderr

    def test_empty_results_folder_only_prints_header(self):
        rows, warnings = self.run_table()
        self.assertEqual(rows, [HEADER, DIVIDER])
        self.assertEqual(warnings, "")

    def test_bad_json_and_non_utf8_do_not_hide_valid_results(self):
        (self.results / "a-broken.json").write_text("{", encoding="utf-8")
        (self.results / "b-non-utf8.json").write_bytes(b"\xff\xfe")
        self.write("c-good.json", record())
        rows, warnings = self.run_table()
        self.assertEqual(rows[:2], [HEADER, DIVIDER])
        self.assertEqual(len(rows), 3)
        self.assertIn("| Ed25519 |  | example-board | verify |  | 12 |  |  |", rows[2])
        self.assertIn("Warning: a-broken.json:", warnings)
        self.assertIn("Warning: b-non-utf8.json:", warnings)

    def test_pipes_and_newlines_are_escaped_in_cells(self):
        self.write("record.json", record(
            target="test|board",
            case="verify\r\nagain",
            parameters="a|b\nc",
            implementation={
                "source": "https://example.com/sample.git",
                "revision": "v1.0",
            },
        ))
        rows, warnings = self.run_table()
        self.assertEqual(warnings, "")
        self.assertEqual(rows[2:], [
            r"| Ed25519 | a\|b c | test\|board | verify  again |  | 12 |  |  | "
            "[sample](https://example.com/sample.git) | `v1.0` |",
        ])

    def test_non_https_source_is_not_a_markdown_link(self):
        url = "http://example.com/sample.git"
        self.write("record.json", record(implementation={
            "source": url, "revision": "v1.0",
        }))
        rows, warnings = self.run_table()
        self.assertEqual(warnings, "")
        self.assertIn(f"| {url} |", rows[2])
        self.assertNotIn("](", rows[2])

    def test_records_are_sorted_and_zero_measurements_are_visible(self):
        self.write("records.json", [
            record(algorithm="ML-DSA-44"),
            record(target="z-board"),
            record(target="a-board", stack_bytes=0, cycles=0, clock_hz=1),
        ])
        rows, warnings = self.run_table()
        self.assertEqual(warnings, "")
        self.assertEqual(len(rows), 5)
        self.assertIn("| Ed25519 |  | a-board | verify |  | 0 | 0 | 1 |", rows[2])
        self.assertIn("| Ed25519 |  | z-board |", rows[3])
        self.assertIn("| ML-DSA-44 |", rows[4])
