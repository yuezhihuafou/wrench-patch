"""Exercise the public module entry point in a fresh Python process."""

import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]


def run_cli(*args):
    return subprocess.run(
        [sys.executable, "-B", "-m", "wrenchpatch", *args],
        cwd=ROOT, capture_output=True, encoding="utf-8", check=False,
    )


class CommandLineTests(unittest.TestCase):
    def scan_example(self, name):
        proc = run_cli("scan", f"examples/{name}.json")
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertEqual(proc.stderr, "")
        return json.loads(proc.stdout)

    def test_scan_single_json_object_and_stable_output(self):
        args = ("scan", "examples/left.json")
        first = run_cli(*args)
        self.assertEqual(first.returncode, 0, first.stderr)
        self.assertEqual(first.stderr, "")
        self.assertEqual(first.stdout, run_cli(*args).stdout)
        result = json.loads(first.stdout)
        self.assertEqual(set(result), {
            "target", "max_ok_nmm", "first_conflict_nmm", "witnesses_mm", "levels",
        })
        self.assertEqual(result["target"], "left")
        self.assertEqual(result["max_ok_nmm"], 4)
        self.assertEqual(result["first_conflict_nmm"], 6)
        self.assertEqual(result["witnesses_mm"], {"left": ["0", "1"], "right": ["6", "4"]})
        self.assertEqual([level["h_nmm"] for level in result["levels"]], [0, 2, 4, 6, 8])
        for level in result["levels"]:
            self.assertEqual(set(level), {"h_nmm", "state", "board", "left", "right"})
            for region in ("board", "left", "right"):
                self.assertEqual(set(level[region]), {"kind", "vertices_mm", "area_mm2"})

    def test_valid_no_solution_is_success(self):
        result = self.scan_example("impossible")
        self.assertIsNone(result["max_ok_nmm"])
        self.assertIsNone(result["first_conflict_nmm"])
        self.assertIsNone(result["witnesses_mm"])
        self.assertEqual(result["levels"][0]["state"], "empty")

    def test_zero_is_distinct_from_null(self):
        result = self.scan_example("fraction")
        self.assertEqual(result["max_ok_nmm"], 0)
        self.assertIsNone(result["first_conflict_nmm"])
        self.assertIsNone(result["witnesses_mm"])
        self.assertEqual(result["levels"][0]["left"]["vertices_mm"], [["1/3", "2"]])
        self.assertEqual(self.scan_example("flat")["first_conflict_nmm"], 0)

    def assert_scan_error(self, path, field=None):
        proc = run_cli("scan", path)
        self.assertEqual(proc.returncode, 2, proc.stderr)
        self.assertEqual(proc.stdout, "")
        self.assertNotIn("Traceback", proc.stderr)
        self.assertTrue(path.name in proc.stderr or (field and field in proc.stderr), proc.stderr)

    def test_missing_or_malformed_file(self):
        with tempfile.TemporaryDirectory(dir=ROOT) as folder:
            path = Path(folder) / "bad.json"
            self.assert_scan_error(path)
            for payload in (b'{"force_n":', b"{} {}", b"\xff"):
                with self.subTest(payload=payload):
                    path.write_bytes(payload)
                    self.assert_scan_error(path)

    def test_invalid_fields(self):
        base = json.loads((ROOT / "examples/left.json").read_text(encoding="utf-8"))
        with tempfile.TemporaryDirectory(dir=ROOT) as folder:
            path = Path(folder) / "input.json"
            for field, value in [
                ("target", "middle"), ("split_mm", [6, 4]),
                ("force_n", [2, True, 2]), ("torque_nmm", [8, -6, 2.0]),
                ("half_widths_nmm", [0, 2, 2]), ("half_widths_nmm", [-1]),
                ("force_n", [2, 2, float("nan")]), ("extra", 0),
            ]:
                with self.subTest(field=field, value=value):
                    path.write_text(json.dumps({**base, field: value}), encoding="utf-8")
                    self.assert_scan_error(path, field)
            del base["plate_mm"]
            path.write_text(json.dumps(base), encoding="utf-8")
            self.assert_scan_error(path, "plate_mm")

    def test_duplicate_keys_dont_silently_replace_readings(self):
        original = (ROOT / "examples/left.json").read_text(encoding="utf-8")
        with tempfile.TemporaryDirectory(dir=ROOT) as folder:
            path = Path(folder) / "ambiguous.json"
            path.write_text(original.replace("{", '{"force_n":[0,0,0],', 1), encoding="utf-8")
            self.assert_scan_error(path, "force_n")

    def test_missing_cli_arguments(self):
        for args in ((), ("scan",), ("demo", "--out")):
            with self.subTest(args=args):
                proc = run_cli(*args)
                self.assertEqual(proc.returncode, 2, proc.stderr)
                self.assertEqual(proc.stdout, "")
                self.assertTrue(proc.stderr)
                self.assertNotIn("Traceback", proc.stderr)
