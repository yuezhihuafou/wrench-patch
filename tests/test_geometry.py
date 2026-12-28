"""Exact closed half-plane, hull, area and moment regressions."""

from fractions import Fraction
import unittest


BOARD = (0, 10, 0, 8)
FORCE = (2, 2, 2)
READING = (8, -6, -2)
BOX = [(-1, 0, 0), (1, 0, 10), (0, -1, 0), (0, 1, 8)]


class GeometryTests(unittest.TestCase):
    def setUp(self):
        from wrenchpatch import geometry
        self.geo = geometry

    def test_half_width_four_preserves_gap_vertex(self):
        board = self.geo.feasible(BOARD, FORCE, READING, 4)
        self.assertEqual(board, [(1, 2), (3, 2), (5, 4), (5, 6), (3, 6), (1, 4)])
        self.assertEqual(self.geo.area(board), 12)
        left = self.geo.feasible((0, 4, 0, 8), FORCE, READING, 4)
        self.assertEqual(left, [(1, 2), (3, 2), (4, 3), (4, 6), (3, 6), (1, 4)])
        self.assertEqual(self.geo.area(left), Fraction(19, 2))
        self.assertEqual(self.geo.feasible((6, 10, 0, 8), FORCE, READING, 4), [])

    def test_half_width_six_closed_segment_and_moments(self):
        right = self.geo.feasible((6, 10, 0, 8), FORCE, READING, 6)
        self.assertEqual(right, [(6, 4), (6, 7)])
        self.assertEqual(self.geo.area(right), 0)
        self.assertEqual(self.geo.torque((0, 1), FORCE), (2, 0, -2))
        self.assertEqual(self.geo.torque(right[0], FORCE), (8, -12, 4))

    def test_constant_rows_and_redundant_parallel_constraints(self):
        redundant = [(0, 0, 0), (0, 0, 1), (2, 0, 20), (1, 0, 11), (0, -2, 0)]
        vertices = self.geo.intersect(iter(BOX + redundant))
        self.assertEqual(vertices, [(0, 0), (10, 0), (10, 8), (0, 8)])
        self.assertEqual(self.geo.intersect(BOX + [(0, 0, -1)]), [])

    def test_hull_removes_collinear_and_interior_points(self):
        cloud = [(2, 2), (1, 1), (0, 2), (2, 0), (1, 0), (2, 0), (0, 0)]
        self.assertEqual(self.geo.hull(cloud), [(0, 0), (2, 0), (2, 2), (0, 2)])

    def test_degenerate_hulls_have_zero_area(self):
        for points, expected in [
            ([], []),
            ([(3, 1)] * 2, [(3, 1)]),
            ([(2, 3), (4, 1), (1, 4), (2, 3)], [(1, 4), (4, 1)]),
            ([(1, 0), (1, 2), (1, -1)], [(1, -1), (1, 2)]),
        ]:
            with self.subTest(points=points):
                vertices = self.geo.hull(points)
                self.assertEqual(vertices, expected)
                self.assertEqual(self.geo.area(vertices), 0)

    def test_zero_and_in_plane_forces(self):
        board = self.geo.feasible(BOARD, (0, 0, 0), (0, 0, 0), 0)
        self.assertEqual(self.geo.area(board), 80)
        self.assertEqual(self.geo.feasible(BOARD, (2, 0, 0), (1, 0, -6), 0), [])
        line = self.geo.feasible(BOARD, (2, 0, 0), (0, 0, -6), 0)
        self.assertEqual(line, [(0, 3), (10, 3)])

    def test_fractional_point_and_torque(self):
        points = self.geo.feasible(BOARD, (0, 0, -3), (-6, 1, 0), 0)
        self.assertEqual(points, [(Fraction(1, 3), 2)])
        prediction = self.geo.torque(points[0], (2, 5, -3))
        self.assertEqual(prediction, (-6, 1, Fraction(-7, 3)))

    def test_sub_float_resolution_strip_and_contradiction(self):
        # Adjacent x bounds 1 and 1 + 1/n would coincide in binary64.
        n = 2**60
        edge = Fraction(n + 1, n)
        strip = self.geo.intersect(BOX + [(-1, 0, -1), (n, 0, n + 1)])
        self.assertEqual(strip, [(1, 0), (edge, 0), (edge, 8), (1, 8)])
        self.assertTrue(all(isinstance(c, Fraction) for p in strip for c in p))
        value = self.geo.area(strip)
        self.assertIsInstance(value, Fraction)
        self.assertEqual(value, Fraction(8, n))
        disjoint = BOX + [(1, 0, 1), (-n, 0, -n - 1)]
        self.assertEqual(self.geo.intersect(disjoint), [])

    def test_oblique_fractional_strip_clipped_at_corner(self):
        # On a unit square, |2x - 3y| <= 1 cuts off triangles of area 1/12 and 1/3.
        vertices = self.geo.feasible((0, 1, 0, 1), (3, 2, 0), (0, 0, 0), 1)
        self.assertEqual(vertices, [
            (0, 0), (Fraction(1, 2), 0), (1, Fraction(1, 3)), (1, 1), (0, Fraction(1, 3)),
        ])
        self.assertEqual(self.geo.area(vertices), Fraction(7, 12))
