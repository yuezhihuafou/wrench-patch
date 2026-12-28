"""Input contract and candidate selection for a single synthetic reading."""

from decimal import Decimal
from fractions import Fraction

from .geometry import Point, area, feasible

_LENGTHS = {"plate_mm": 4, "split_mm": 2, "force_n": 3, "torque_nmm": 3}
_FIELDS = {*_LENGTHS, "half_widths_nmm", "target"}


def _validate(data: dict) -> None:
    if not isinstance(data, dict):
        raise ValueError("input must be a JSON object")
    missing = _FIELDS.difference(data)
    if missing:
        raise ValueError("missing fields: " + ", ".join(sorted(missing)))
    extra = data.keys() - _FIELDS
    if extra:
        raise ValueError("unexpected fields: " + ", ".join(sorted(map(str, extra))))
    if data["target"] not in ("left", "right"):
        raise ValueError("target must be 'left' or 'right'")

    for field in (*_LENGTHS, "half_widths_nmm"):
        values = data[field]
        if not isinstance(values, list) or any(type(n) is not int for n in values):
            raise ValueError(f"{field} must be an array of JSON integers")
        if field in _LENGTHS and len(values) != _LENGTHS[field]:
            raise ValueError(f"{field} must contain {_LENGTHS[field]} integers")
    xmin, xmax, ymin, ymax = data["plate_mm"]
    left_max, right_min = data["split_mm"]
    if not xmin < left_max <= right_min < xmax or ymin >= ymax:
        raise ValueError("plate_mm and split_mm require xmin < left_max <= right_min < xmax "
                         "and ymin < ymax")
    widths = data["half_widths_nmm"]
    if not 1 <= len(widths) <= 5 or widths[0] < 0 or any(a >= b for a, b in zip(widths, widths[1:])):
        raise ValueError("half_widths_nmm requires 1 to 5 strictly increasing nonnegative integers")


def _fraction_text(value: Fraction) -> str:
    # Products of valid JSON integers can exceed Python's digit limit.
    # Decimal(int) is exact and leaves the process-wide input limit intact.
    n, d = value.as_integer_ratio()
    return str(Decimal(n)) if d == 1 else f"{Decimal(n)}/{Decimal(d)}"


def _describe(vertices: list[Point]) -> dict:
    return {
        "kind": ("empty", "point", "segment", "polygon")[min(len(vertices), 3)],
        "vertices_mm": [[_fraction_text(x), _fraction_text(y)] for x, y in vertices],
        "area_mm2": _fraction_text(area(vertices)),
    }


def _state(board: dict, left: dict, right: dict) -> str:
    if left["kind"] != "empty":
        return "both" if right["kind"] != "empty" else "left_only"
    if right["kind"] != "empty":
        return "right_only"
    return "empty" if board["kind"] == "empty" else "gap_only"


def scan(data: dict) -> dict:
    """Return all level geometries and the best *listed* target-only width."""
    _validate(data)
    xmin, xmax, ymin, ymax = data["plate_mm"]
    left_max, right_min = data["split_mm"]
    regions = {
        "board": (xmin, xmax, ymin, ymax),
        "left": (xmin, left_max, ymin, ymax),
        "right": (right_min, xmax, ymin, ymax),
    }
    target = data["target"]
    maximum = conflict = witnesses = None
    levels = []
    for h in data["half_widths_nmm"]:
        shapes = {
            name: _describe(feasible(rect, data["force_n"], data["torque_nmm"], h))
            for name, rect in regions.items()
        }
        state = _state(**shapes)
        levels.append({"h_nmm": h, "state": state, **shapes})
        if state == f"{target}_only":
            maximum = h
        if state == "both" and conflict is None:
            conflict = h
            # The hull starts at the minimum in numeric (x, y) order.
            witnesses = {side: shapes[side]["vertices_mm"][0] for side in ("left", "right")}

    return {
        "target": target,
        "max_ok_nmm": maximum,
        "first_conflict_nmm": conflict,
        "witnesses_mm": witnesses,
        "levels": levels,
    }
