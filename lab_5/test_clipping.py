import unittest

from app import EXAMPLES, WINDOW, calculate
from polygons import signed_area
from segments import EPS, METHODS, clip_segments


class ClippingTests(unittest.TestCase):
    def test_boundary_segments(self):
        cases = [
            ([[-7, 3], [6, 3]], [(-4, 3), (4, 3)]),
            ([[-4, -3], [-4, -3]], [(-4, -3), (-4, -3)]),
            ([[-8, 1], [0, -7]], [(-4, -3), (-4, -3)]),
            ([[5, -2], [5, 2]], None),
        ]
        for method in METHODS:
            for segment, expected in cases:
                with self.subTest(method=method, segment=segment):
                    visible, stats = clip_segments([segment], WINDOW, method)
                    if expected is None:
                        self.assertEqual(visible, [])
                        self.assertEqual(stats["rejected"], 1)
                    else:
                        self.assertEqual(len(visible), 1)
                        for point, target in zip(visible[0], expected):
                            for actual, wanted in zip(point, target):
                                self.assertAlmostEqual(actual, wanted, delta=EPS)

    def test_polygon_components(self):
        cases = [
            ("Распад на две части", 2, 0, 24),
            ("Внутреннее отверстие", 1, 1, 40),
            ("Ребро через вершину", 1, 0, 44),
            ("Самопересечение", 2, 0, 80/3),
        ]
        for name, parts, holes, area in cases:
            with self.subTest(name=name):
                result = calculate(dict(EXAMPLES[name], window=WINDOW, method="weiler"))
                self.assertEqual(result["parts"], parts)
                self.assertEqual(result["holes"], holes)
                self.assertAlmostEqual(sum(map(signed_area, result["rings"])), area, delta=EPS)

    def test_coincident_and_touching_windows(self):
        square = [[0, 0], [2, 0], [2, 2], [0, 2]]
        for window, area in [([0, 0, 2, 2], 4), ([1, 0, 3, 2], 2),
                             ([2, 0, 3, 2], 0), ([2, 2, 3, 3], 0)]:
            with self.subTest(window=window):
                result = calculate(dict(rings=[square], window=window, method="weiler"))
                self.assertAlmostEqual(sum(map(signed_area, result["rings"])), area, delta=EPS)


if __name__ == "__main__":
    unittest.main()
