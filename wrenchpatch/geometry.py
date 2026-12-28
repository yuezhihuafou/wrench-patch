"""Exact geometry for a point force on the plane z = 0."""

from collections.abc import Iterable, Sequence
from fractions import Fraction
from itertools import combinations

Point = tuple[Fraction, Fraction]
HalfPlane = tuple[int, int, int]  # a*x + b*y <= c


def torque(point: Point, force: Sequence[int]) -> tuple[Fraction, Fraction, Fraction]:
    """Return (x, y, 0) cross F in N·mm."""
    x, y = map(Fraction, point)
    fx, fy, fz = force
    return y * fz, -x * fz, x * fy - y * fx


def _turn(a: Point, b: Point, c: Point) -> Fraction:
    return (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])


def hull(points: Iterable[Point]) -> list[Point]:
    """Canonical CCW boundary. Collinear input retains only the two extrema."""
    ordered = sorted(set(points))
    if len(ordered) < 2:
        return ordered

    def chain(sequence: Iterable[Point]) -> list[Point]:
        side = []
        for p in sequence:
            while len(side) >= 2 and _turn(side[-2], side[-1], p) <= 0:
                side.pop()
            side.append(p)
        return side

    return chain(ordered)[:-1] + chain(reversed(ordered))[:-1]


def area(vertices: Sequence[Point]) -> Fraction:
    """Unsigned shoelace area, also zero for empty, point and segment."""
    twice = sum(vertices[i - 1][0] * y - vertices[i - 1][1] * x
                for i, (x, y) in enumerate(vertices))
    return Fraction(abs(twice), 2)


def intersect(constraints: Iterable[HalfPlane]) -> list[Point]:
    """Intersect closed half-planes whose common region is bounded.

    Every extreme point lies on two independent boundaries, even when
    the feasible set has collapsed to a single point or segment.
    """
    planes = []
    for a, b, c in constraints:
        if a == b == 0:
            if c < 0:
                return []
        else:
            planes.append((a, b, c))

    candidates = set()
    for (a, b, c), (d, e, f) in combinations(planes, 2):
        determinant = a * e - b * d
        if determinant == 0:
            continue
        x = Fraction(c * e - b * f, determinant)
        y = Fraction(a * f - c * d, determinant)
        if all(u * x + v * y <= w for u, v, w in planes):
            candidates.add((x, y))
    return hull(candidates)


def feasible(rect: Sequence[int], force: Sequence[int],
             measured: Sequence[int], h: int) -> list[Point]:
    """Clip a closed rectangle to the three independent moment intervals."""
    xmin, xmax, ymin, ymax = rect
    bounds = [(-1, 0, -xmin), (1, 0, xmax), (0, -1, -ymin), (0, 1, ymax)]
    fx, fy, fz = force
    rows = ((0, fz), (-fz, 0), (fy, -fx))
    for (a, b), t in zip(rows, measured, strict=True):
        bounds.extend(((a, b, t + h), (-a, -b, h - t)))
    return intersect(bounds)
