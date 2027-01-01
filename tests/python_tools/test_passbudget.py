"""Check the simulator's printed arithmetic using synthetic inputs."""

from pathlib import Path
import subprocess
import sys
import unittest

SCRIPT = Path(__file__).resolve().parents[2] / "sim" / "passbudget.py"


class PassBudgetTests(unittest.TestCase):
    def run_mode(self, *args):
        result = subprocess.run(
            [sys.executable, "-B", str(SCRIPT), "--bps", "128",
             "--efficiency", "0.5", "--pass-minutes", "1", "--commands", "3",
             *args],
            capture_output=True, text=True, check=True,
        )
        self.assertEqual(result.stderr, "")
        row = next(line for line in result.stdout.splitlines()
                   if line.startswith("Ed25519"))
        return row.split()

    def test_per_command_row(self):
        # Synthetic capacity: 128 * 0.5 * 60 = 3840 bits.
        # Three 64-byte signatures occupy 1536 bits, or 40%.
        self.assertEqual(self.run_mode(), ["Ed25519", "64", "32", "40.0%"])

    def test_manifest_row(self):
        # One 64-byte signature plus three 32-byte hashes occupies
        # 1280 of the same 3840 bits, or 33.3% after rounding.
        self.assertEqual(
            self.run_mode("--manifest"),
            ["Ed25519", "64", "40.0%", "33.3%"],
        )
