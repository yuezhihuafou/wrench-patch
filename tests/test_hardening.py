"""Large exact output must not require a global change to integer parsing."""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from wrenchpatch import scan


class DerivedIntegerTests(unittest.TestCase):
    def setUp(self):
        path = Path(__file__).resolve().parents[1] / "examples" / "zero.json"
        self.data = json.loads(path.read_text(encoding="utf-8"))
        self.limit = sys.get_int_max_str_digits()

    def tearDown(self):
        self.assertEqual(sys.get_int_max_str_digits(), self.limit)

    def test_area_numerator(self):
        side = 10 ** 2200
        self.data["plate_mm"] = [-side, side, 0, side]
        board = scan(self.data)["levels"][0]["board"]
        self.assertEqual(board["area_mm2"], "2" + "0" * 4400)
        self.assertEqual(board["vertices_mm"][0], ["-1" + "0" * 2200, "0"])

    def test_area_denominator(self):
        self.data.update(force_n=[0, 0, 10 ** 2200], half_widths_nmm=[3])
        board = scan(self.data)["levels"][0]["board"]
        self.assertEqual(board["area_mm2"], "9/1" + "0" * 4400)


class CliOutputTests(unittest.TestCase):
    root = Path(__file__).resolve().parents[1]

    def test_closed_pipe(self):
        read_fd, write_fd = os.pipe()
        os.close(read_fd)
        with os.fdopen(write_fd, "wb") as pipe:
            proc = subprocess.run(
                [sys.executable, "-B", "-m", "wrenchpatch", "scan", "examples/left.json"],
                cwd=self.root, stdout=pipe, stderr=subprocess.PIPE, timeout=10,
            )
        self.assertEqual(proc.returncode, 2, proc.stderr)
        self.assertIn(b"stdout", proc.stderr)
        self.assertNotIn(b"Exception ignored", proc.stderr)

    def test_preserve_fixed_inputs(self):
        with tempfile.TemporaryDirectory() as tmp:
            for folder in ("wrenchpatch", "examples"):
                shutil.copytree(self.root / folder, Path(tmp, folder))
            for src in ("examples/right.json", "wrenchpatch/template.html"):
                original = Path(tmp, src)
                contents = original.read_bytes()
                alias = Path(tmp, original.name + ".html")
                alias.hardlink_to(original)
                for dest in (original, alias, original.parent / "new" / ".." / original.name):
                    proc = subprocess.run(
                        [sys.executable, "-B", "-m", "wrenchpatch", "demo", "--out", dest],
                        cwd=tmp, capture_output=True, timeout=10,
                    )
                    self.assertEqual(original.read_bytes(), contents)
                    self.assertEqual(proc.returncode, 2, proc.stderr)
                    self.assertIn(b"overwrite", proc.stderr)
