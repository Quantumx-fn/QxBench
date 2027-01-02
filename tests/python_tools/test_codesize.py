"""Exercise the GNU ld map reader using a small fabricated map."""

from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SCRIPT = Path(__file__).resolve().parents[2] / "tools" / "codesize.py"
MAP = """Discarded input sections
 .text.dead     0x00000000 0x80 build/example.o

Linker script and memory map

 .text.start    0x00000100 0x10 build/example.o
 .text.long_function_name
                0x00000110 0x0c build/example.o
 .text.other    0x0000011c 0x20 build/other.o
 .text.also     0x0000013c 0x40 build/example.o.extra
 .rodata        0x00000200 0x08 build/example.o
 .data.item     0x00000300 0x04 build/example.o
 .bss.item      0x00000400 0x06 build/example.o
 .debug_info    0x00000000 0x09 build/example.o
 .comment       0x00000000 0x03 build/example.o
 .ARM.attributes
                0x00000000 0x02 build/example.o
 .custom        0x00000500 0x05 build/example.o
"""


class CodeSizeTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.path = Path(directory.name) / "synthetic.map"
        self.path.write_text(MAP, encoding="utf-8")

    def run_codesize(self, obj):
        return subprocess.run(
            [sys.executable, "-B", str(SCRIPT), str(self.path), obj],
            capture_output=True, text=True,
        )

    def test_kept_sections_are_counted_for_exact_object(self):
        result = self.run_codesize("build/example.o")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stderr, "")
        code, breakdown = result.stdout.splitlines()
        self.assertEqual(code, "code_bytes 28")
        # Includes wrapped section names, excludes discarded sections and
        # other objects; debug/comment/attributes are not loaded.
        values = breakdown.split()
        self.assertEqual(dict(zip(values[::2], map(int, values[1::2]))), {
            "text": 28, "rodata": 8, "data": 4, "bss": 6,
            "other": 5, "not_loaded": 14,
        })

    def test_missing_object_exits_unsuccessfully(self):
        result = self.run_codesize("build/missing.o")
        self.assertEqual(result.returncode, 1)
        self.assertIn("build/missing.o: not found", result.stdout)
