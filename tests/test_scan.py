"""Decision tests, including an independent 3-D cross product and containment check."""

import json
import unittest
from copy import deepcopy
from fractions import Fraction
from pathlib import Path

EXAMPLES = Path(__file__).resolve().parents[1] / "examples"
EXPECTED = {
    "left": (4, 6, ["left_only"] * 3 + ["both"] * 2),
    "right": (4, 6, ["right_only"] * 3 + ["both"] * 2),
    "gap": (None, 2, ["gap_only", "both"]),
    "flat": (None, 0, ["both"]),
    "impossible": (None, None, ["empty"]),
    "fraction": (0, None, ["left_only"]),
    "late": (2, None, ["empty", "left_only"]),
    "zero": (None, 0, ["both"]),
}


def example(name="left"):
    return json.loads((EXAMPLES / f"{name}.json").read_text(encoding="utf-8"))


def cross(a, b):
    return tuple(a[i - 2] * b[i - 1] - a[i - 1] * b[i - 2] for i in range(3))


def turn(a, b, p):
    return (b[0] - a[0]) * (p[1] - a[1]) - (b[1] - a[1]) * (p[0] - a[0])


def contains(vertices, p):
    if len(vertices) < 2:
        return p in vertices
    if len(vertices) == 2:
        a, b = vertices
        return a <= p <= b and turn(a, b, p) == 0
    return all(turn(vertices[i - 1], b, p) >= 0 for i, b in enumerate(vertices))


def points(shape):
    return [tuple(map(Fraction, p)) for p in shape["vertices_mm"]]


class ScanTests(unittest.TestCase):
    def setUp(self):
        from wrenchpatch import scan
        self.scan = scan

    def test_all_candidate_decisions(self):
        self.assertEqual({p.stem for p in EXAMPLES.glob("*.json")}, set(EXPECTED))
        for name, (maximum, conflict, states) in EXPECTED.items():
            with self.subTest(case=name):
                data = example(name)
                original = deepcopy(data)
                result = self.scan(data)
                self.assertEqual(data, original)
                self.assertEqual(result, self.scan(data))
                self.assertEqual(set(result), {"target", "max_ok_nmm", "first_conflict_nmm",
                                                "witnesses_mm", "levels"})
                self.assertEqual(result["target"], data["target"])
                self.assertEqual(result["max_ok_nmm"], maximum)
                self.assertEqual(result["first_conflict_nmm"], conflict)
                levels = result["levels"]
                self.assertEqual([r["h_nmm"] for r in levels], data["half_widths_nmm"])
                self.assertEqual([r["state"] for r in levels], states)
                if conflict is None:
                    self.assertIsNone(result["witnesses_mm"])
                else:
                    first = levels[states.index("both")]
                    for side in ("left", "right"):
                        witness = result["witnesses_mm"][side]
                        self.assertEqual(tuple(map(Fraction, witness)), min(points(first[side])))

    def test_four_without_prior_and_six_with_segment(self):
        result = self.scan(example())
        four, six = result["levels"][2:4]
        self.assertEqual(four["board"], {
            "kind": "polygon", "area_mm2": "12",
            "vertices_mm": [["1", "2"], ["3", "2"], ["5", "4"],
                            ["5", "6"], ["3", "6"], ["1", "4"]],
        })
        self.assertFalse(contains(points(four["left"]), (5, 4)))
        self.assertEqual(four["left"]["area_mm2"], "19/2")
        self.assertEqual(four["right"], dict(kind="empty", vertices_mm=[], area_mm2="0"))
        self.assertEqual(six["right"], dict(kind="segment", area_mm2="0",
                                             vertices_mm=[["6", "4"], ["6", "7"]]))
        self.assertEqual(result["witnesses_mm"], {"left": ["0", "1"], "right": ["6", "4"]})
        data = example()
        for side, prediction, error in [("left", (2, 0, -2), (6, 6, 0)),
                                        ("right", (8, -12, 4), (0, 6, 6))]:
            r = (*map(Fraction, result["witnesses_mm"][side]), 0)
            actual = cross(r, data["force_n"])
            self.assertEqual(actual, prediction)
            self.assertEqual(tuple(abs(a-b) for a, b in zip(actual, data["torque_nmm"])), error)

    def test_plate_parallel_gap_fraction_and_late_entry(self):
        for name, index, kind, vertices in [
            ("flat", 0, "segment", [["0", "3"], ["10", "3"]]),
            ("impossible", 0, "empty", []),
            ("gap", 0, "point", [["5", "4"]]),
            ("fraction", 0, "point", [["1/3", "2"]]),
            ("late", 1, "segment", [["0", "4"], ["0", "5"]]),
        ]:
            with self.subTest(case=name):
                board = self.scan(example(name))["levels"][index]["board"]
                self.assertEqual(board, dict(kind=kind, vertices_mm=vertices, area_mm2="0"))

    def test_zero_force_does_not_constrain_position(self):
        level = self.scan(example("zero"))["levels"][0]
        self.assertEqual(level["board"]["area_mm2"], "80")
        self.assertEqual(level["left"]["area_mm2"], "32")
        self.assertEqual(level["right"]["area_mm2"], "32")

    def test_closed_zones_shared_edge(self):
        result = self.scan(example("gap") | {"split_mm": [5, 5]})
        self.assertEqual(result["first_conflict_nmm"], 0)
        self.assertIsNone(result["max_ok_nmm"])
        self.assertEqual(result["witnesses_mm"], {"left": ["5", "4"], "right": ["5", "4"]})

    def test_fractional_conflict_with_zero_error(self):
        # 2x - 3y = -1 intersects both closed zones.
        data = example("flat") | {"force_n": [3, 2, 0], "torque_nmm": [0, 0, -1]}
        result = self.scan(data)
        self.assertEqual(result["first_conflict_nmm"], 0)
        self.assertEqual(result["witnesses_mm"], {"left": ["0", "1/3"], "right": ["6", "13/3"]})
        for point in result["witnesses_mm"].values():
            predicted = cross((*map(Fraction, point), 0), data["force_n"])
            self.assertEqual(predicted, (0, 0, -1))

    def test_only_requested_side_and_listed_widths(self):
        data = example() | {"half_widths_nmm": [1, 3, 8]}
        self.assertEqual(self.scan(data)["max_ok_nmm"], 3)
        other = self.scan(data | {"target": "right"})
        self.assertIsNone(other["max_ok_nmm"])
        self.assertEqual(other["first_conflict_nmm"], 8)

    def test_every_vertex_shape_and_nesting(self):
        for name in EXPECTED:
            data = example(name)
            xmin, xmax, ymin, ymax = data["plate_mm"]
            left_max, right_min = data["split_mm"]
            previous = {}
            for row in self.scan(data)["levels"]:
                h = row["h_nmm"]
                self.assertEqual(set(row), {"state", "h_nmm", "board", "left", "right"})
                for key, low, high in [("board", xmin, xmax), ("left", xmin, left_max),
                                       ("right", right_min, xmax)]:
                    with self.subTest(case=name, h=h, region=key):
                        shape = row[key]
                        vertices = points(shape)
                        self.assertEqual(set(shape), {"kind", "vertices_mm", "area_mm2"})
                        kinds = ("empty", "point", "segment", "polygon")
                        self.assertEqual(shape["kind"], kinds[min(len(vertices), 3)])
                        self.assertEqual(len(set(vertices)), len(vertices))
                        if vertices:
                            self.assertEqual(vertices[0], min(vertices))
                        for i, (x, y) in enumerate(vertices):
                            self.assertEqual(shape["vertices_mm"][i], [str(x), str(y)])
                            self.assertTrue(low <= x <= high and ymin <= y <= ymax)
                            predicted = cross((x, y, 0), data["force_n"])
                            for a, b in zip(predicted, data["torque_nmm"]):
                                self.assertLessEqual(abs(a - b), h)
                            if len(vertices) >= 3:
                                self.assertGreater(turn(vertices[i-2], vertices[i-1], (x, y)), 0)
                            self.assertTrue(contains(points(row["board"]), (x, y)))
                        # Sum a fan of triangles, independently of the shoelace formula.
                        area = sum((turn(vertices[0], vertices[i-1], vertices[i]) / 2
                                    for i in range(2, len(vertices))), Fraction())
                        self.assertEqual(shape["area_mm2"], str(area))
                        for p in previous.get(key, []):
                            self.assertTrue(contains(vertices, p))
                        previous[key] = vertices

    def test_required_fields_only(self):
        data = example()
        for field in data:
            with self.subTest(field=field), self.assertRaisesRegex(ValueError, field):
                self.scan({k: v for k, v in data.items() if k != field})
        with self.assertRaisesRegex(ValueError, "extra"):
            self.scan(data | {"extra": 1})
        for invalid in (None, [], 7, "left"):
            with self.subTest(root=invalid), self.assertRaises(ValueError):
                self.scan(invalid)

    def test_reject_invalid_arrays_and_numbers(self):
        data = example()
        for field, value in data.items():
            if field == "target":
                continue
            for wrong in (None, tuple(value), "123", {}, [], [True], [1, 2, 3, 4, 5, 6]):
                with self.subTest(field=field, wrong=wrong), self.assertRaisesRegex(ValueError, field):
                    self.scan(data | {field: wrong})
            for bad in (False, True, 0.0, float("nan"), float("inf"), "1", None, []):
                with self.subTest(field=field, bad=bad), self.assertRaisesRegex(ValueError, field):
                    self.scan(data | {field: [bad, *value[1:]]})

    def test_reject_invalid_bounds_targets_widths(self):
        for field, invalid in {
            "target": ["both", "LEFT", 0, None, []],
            "split_mm": [[0, 6], [6, 4], [4, 10]],
            "plate_mm": [[0, 10, 4, 4], [0, 10, 8, -1], [10, 0, 0, 8]],
            "half_widths_nmm": [[-1], [1, 1], [1, 0], [], list(range(6))],
        }.items():
            for wrong in invalid:
                with self.subTest(field=field, wrong=wrong), self.assertRaisesRegex(ValueError, field):
                    self.scan(example() | {field: wrong})
