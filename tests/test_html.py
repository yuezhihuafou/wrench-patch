"""Check the portable artifact without requiring a browser or a web server."""

import json
import re
import tempfile
import unittest
from fractions import Fraction
from html.parser import HTMLParser
from pathlib import Path

from test_cli import ROOT, run_cli
from test_scan import EXPECTED, cross, example


class Page(HTMLParser):
    def __init__(self):
        super().__init__()
        self.controls = {}
        self.resources = []
        self.scripts = {}
        self.script = None

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if "id" in attrs:
            self.controls[attrs["id"]] = (tag, attrs)
        for name in ("src", "srcset", "href", "poster", "data", "action"):
            if name in attrs and not attrs[name].startswith("#"):
                self.resources.append((tag, attrs[name]))
        if tag == "script" and attrs.get("type") == "application/json":
            self.script = attrs["id"]
            self.scripts[self.script] = ""

    def handle_data(self, data):
        if self.script:
            self.scripts[self.script] += data

    def handle_endtag(self, tag):
        if tag == "script":
            self.script = None


class HtmlTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with tempfile.TemporaryDirectory(dir=ROOT) as temp:
            path = Path(temp) / "nested" / "demo.html"
            proc = run_cli("demo", "--out", path)
            if proc.returncode:
                raise AssertionError(proc.stderr)
            cls.html = path.read_text(encoding="utf-8")
        cls.page = Page()
        cls.page.feed(cls.html)
        cls.page.close()
        cls.cases = json.loads(cls.page.scripts["cases"])

    def test_generated_cases_match_files_and_cli(self):
        self.assertEqual(set(self.cases), set(EXPECTED))
        for name, case in self.cases.items():
            with self.subTest(case=name):
                proc = run_cli("scan", f"examples/{name}.json")
                self.assertEqual(proc.returncode, 0, proc.stderr)
                self.assertEqual(case, {"input": example(name), "result": json.loads(proc.stdout)})

    def test_displayed_predictions_and_limits(self):
        checks = json.loads(self.page.scripts["checks"])
        self.assertEqual(set(checks), set(self.cases))
        for name, case in self.cases.items():
            data, result = case["input"], case["result"]
            witnesses = result["witnesses_mm"] or {}
            self.assertEqual(set(checks[name]), set(witnesses))
            for side, coords in witnesses.items():
                with self.subTest(case=name, zone=side):
                    r = (*map(Fraction, coords), 0)
                    predicted = cross(r, data["force_n"])
                    errors = [abs(m - t) for m, t in zip(predicted, data["torque_nmm"])]
                    self.assertEqual(checks[name][side], {
                        "predicted_nmm": list(map(str, predicted)),
                        "errors_nmm": list(map(str, errors)),
                    })
                    self.assertLessEqual(max(errors), result["first_conflict_nmm"])

    def test_keyboard_controls_and_summary(self):
        for key, tag in (("case", "select"), ("conflict", "button"), ("plate", "svg"),
                         ("board-only", "input")):
            self.assertEqual(self.page.controls[key][0], tag)
        self.assertEqual(self.page.controls["board-only"][1]["type"], "checkbox")
        self.assertIn("levels", self.page.controls)
        for phrase in ("仅看整板", "查看首次冲突", "先验", "候选中最大可用半宽 4 N·mm，6 N·mm 起两区均可"):
            self.assertIn(phrase, self.html)

    def test_offline_and_self_contained(self):
        self.assertEqual(self.page.resources, [])
        self.assertNotRegex(self.html, re.compile(
            r"@import|url\(\s*[^#]|\b(fetch|WebSocket|XMLHttpRequest|EventSource)\b", re.I
        ))
        self.assertNotIn("{{", self.html)

    def test_shipped_demo_is_current(self):
        self.assertEqual((ROOT / "wrench-demo.html").read_bytes(), self.html.encode("utf-8"))

    def test_demo_is_reproducible(self):
        with tempfile.TemporaryDirectory(dir=ROOT) as temp:
            path = Path(temp) / "second.html"
            proc = run_cli("demo", "--out", path)
            self.assertEqual(proc.returncode, 0, proc.stderr)
            self.assertEqual(path.read_text(encoding="utf-8"), self.html)
