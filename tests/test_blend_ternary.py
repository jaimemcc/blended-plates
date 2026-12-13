import itertools
import math
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import blend_ternary as plot
from slider_viewer import load_macronutrients, ternary_xy


class BlendFigureTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.macros = load_macronutrients(
            Path(__file__).resolve().parents[1] / "macronutrients.csv"
        )

    def test_scale_uses_calorie_midpoints_and_expands_symmetrically(self):
        pair = ("fusilli", "meatballs")
        for extent, fractions in ((50, (0.5, 0.5)), (75, (0.25, 0.75)),
                                  (100, (0, 1))):
            points = plot.region_points(self.macros, [pair], extent)
            for point, fraction in zip(points, fractions):
                pasta = self.macros["fusilli"]
                meat = self.macros["meatballs"]
                pasta_weight = fraction / (
                    4 * pasta["carbs_per_gram"] + 9 * pasta["fat_per_gram"]
                    + 4 * pasta["protein_per_gram"]
                )
                meat_weight = (1 - fraction) / (
                    4 * meat["carbs_per_gram"] + 9 * meat["fat_per_gram"]
                    + 4 * meat["protein_per_gram"]
                )
                grams = [pasta_weight * pasta[key] + meat_weight * meat[key]
                         for key in ("carbs_per_gram", "fat_per_gram", "protein_per_gram")]
                energy = [grams[0] * 4, grams[1] * 9, grams[2] * 4]
                expected = ternary_xy(*(100 * value / sum(energy) for value in energy))
                for actual, wanted in zip(point, expected):
                    self.assertAlmostEqual(actual, wanted)

    def test_energy_coordinates_count_fat_as_nine_kcal_per_gram(self):
        macros = {
            "starch": {"carbs_per_gram": 0.1, "fat_per_gram": 0.1, "protein_per_gram": 0.1},
            "meat": {"carbs_per_gram": 0.0, "fat_per_gram": 0.0, "protein_per_gram": 0.2},
        }
        pure = plot.blend_point(macros, ("starch", "meat"), 1)
        midpoint = plot.blend_point(macros, ("starch", "meat"), 0.5)
        self.assertAlmostEqual(pure[0], 100 * (9 / 17 + 2 / 17))
        self.assertAlmostEqual(pure[1], 100 * (4 / 17) * math.sqrt(3) / 2)
        self.assertAlmostEqual(midpoint[0], (50 + pure[0]) / 2)
        self.assertAlmostEqual(midpoint[1], (50 * math.sqrt(3) + pure[1]) / 2)

    def test_convex_hull_handles_degenerate_and_interior_points(self):
        self.assertEqual(plot.convex_hull([]), [])
        self.assertEqual(plot.convex_hull([(0, 0), (1, 0), (2, 0)]), [(0, 0), (2, 0)])
        self.assertEqual(
            set(plot.convex_hull([(0, 0), (4, 0), (0, 4), (1, 1), (0, 0)])),
            {(0, 0), (4, 0), (0, 4)},
        )

    def test_equal_weight_average_region(self):
        segments = [((0, 0), (2, 0)), ((0, 0), (0, 2))]
        self.assertEqual(
            set(plot.average_region(segments)),
            {(0, 0), (1, 0), (1, 1), (0, 1)},
        )
        self.assertEqual(plot.average_region([]), [])
        self.assertEqual(plot.average_region([((2, 3), (2, 3))]), [(2, 3)])
        self.assertEqual(plot.average_region([((0, 0), (2, 0))]), [(0, 0), (2, 0)])

    def test_average_region_uses_one_choice_from_each_selected_pair(self):
        pairs = plot.PAIRS
        segments = [
            (plot.blend_point(self.macros, pair, 0.45),
             plot.blend_point(self.macros, pair, 0.55))
            for pair in pairs
        ]
        all_means = [
            (sum(point[0] for point in choices) / len(pairs),
             sum(point[1] for point in choices) / len(pairs))
            for choices in itertools.product(*segments)
        ]
        expected = plot.convex_hull(all_means)
        self.assertEqual(plot.average_region(segments), expected)
        midpoint_segments = [
            (plot.blend_point(self.macros, pair, 0.5),) * 2 for pair in pairs
        ]
        midpoint_region = plot.average_region(midpoint_segments)
        self.assertEqual(len(midpoint_region), 1)
        for axis in (0, 1):
            expected_midpoint = sum(segment[0][axis] for segment in midpoint_segments) / len(pairs)
            self.assertAlmostEqual(midpoint_region[0][axis], expected_midpoint)

    def test_region_expands_and_selected_pairs_change_it(self):
        def area(points):
            hull = plot.convex_hull(points)
            return abs(sum(a[0] * b[1] - b[0] * a[1]
                           for a, b in zip(hull, hull[1:] + hull[:1]))) / 2

        areas = [area(plot.region_points(self.macros, plot.PAIRS, extent))
                 for extent in (50, 75, 100)]
        self.assertGreater(areas[0], 0)
        self.assertGreater(areas[1], areas[0])
        self.assertGreater(areas[2], areas[1])
        self.assertLess(area(plot.region_points(self.macros, plot.PAIRS[:3], 100)), areas[2])

    def test_controls_update_lines_markers_and_polygon(self):
        app = plot.BlendFigure(self.macros)
        app.attributes("-alpha", 0.0)
        try:
            for size in ("1024x768", "820x600"):
                app.geometry(size + "+0+0")
                app.update()
                for widget in (*app.pair_checks.values(), app.region_check, app.average_check,
                               app.extent_scale, app.scale_info, app.note,
                               app.canvas.get_tk_widget()):
                    self.assertTrue(widget.winfo_ismapped())
                    x = widget.winfo_rootx() - app.winfo_rootx()
                    y = widget.winfo_rooty() - app.winfo_rooty()
                    self.assertGreaterEqual(x, 0)
                    self.assertGreaterEqual(y, 0)
                    self.assertLessEqual(x + widget.winfo_width(), app.winfo_width())
                    self.assertLessEqual(y + widget.winfo_height(), app.winfo_height())
                    if widget is not app.canvas.get_tk_widget():
                        self.assertGreaterEqual(widget.winfo_height(), widget.winfo_reqheight())
            self.assertEqual(len(app.lines), 9)
            self.assertTrue(all(line.get_visible() for line in app.lines.values()))
            self.assertTrue(app.polygon.get_visible())
            self.assertTrue(app.average_polygon.get_visible())
            self.assertEqual(len(app.boundaries.get_offsets()), 18)
            pair = plot.PAIRS[0]
            start = plot.blend_point(self.macros, pair, 0)
            end = plot.blend_point(self.macros, pair, 1)
            self.assertEqual(tuple(app.lines[pair].get_xdata()), (start[0], end[0]))
            self.assertEqual(tuple(app.lines[pair].get_ydata()), (start[1], end[1]))
            app.pair_checks[pair].invoke()
            app.extent_scale.set(50)
            app.update()
            self.assertFalse(app.lines[pair].get_visible())
            self.assertEqual(len(app.boundaries.get_offsets()), 16)
            self.assertFalse(app.average_polygon.get_visible())
            selected = plot.PAIRS[1:]
            mean_midpoint = tuple(
                sum(plot.blend_point(self.macros, item, 0.5)[axis] for item in selected)
                / len(selected) for axis in (0, 1)
            )
            self.assertEqual(app.average_outline.get_marker(), "o")
            self.assertAlmostEqual(app.average_outline.get_xdata()[0], mean_midpoint[0])
            self.assertAlmostEqual(app.average_outline.get_ydata()[0], mean_midpoint[1])
            first_selected = plot.PAIRS[1]
            for actual, expected in zip(app.boundaries.get_offsets()[0],
                                        plot.blend_point(self.macros, first_selected, 0.5)):
                self.assertAlmostEqual(actual, expected)
            self.assertIn("50-50%", app.scale_info.cget("text"))
            app.region_check.invoke()
            self.assertFalse(app.polygon.get_visible())
            self.assertEqual(len(app.boundaries.get_offsets()), 0)
            self.assertEqual(len(app.average_outline.get_xdata()), 1)
            app.extent_scale.set(55)
            app.update()
            self.assertTrue(app.average_polygon.get_visible())
            self.assertFalse(app.polygon.get_visible())
            app.average_check.invoke()
            self.assertEqual(len(app.average_outline.get_xdata()), 0)
            self.assertFalse(app.average_polygon.get_visible())
            app.region_check.invoke()
            app.average_check.invoke()
            for var in app.pair_vars.values():
                var.set(False)
            app.update_plot()
            self.assertFalse(app.polygon.get_visible())
            self.assertFalse(app.average_polygon.get_visible())
            self.assertEqual(len(app.average_outline.get_xdata()), 0)
            self.assertIn("Select at least one pairing", app.status.cget("text"))
            app.pair_checks[plot.PAIRS[0]].invoke()
            self.assertFalse(app.average_polygon.get_visible())
            self.assertEqual(len(app.average_outline.get_xdata()), 2)
        finally:
            app.update_idletasks()
            app.destroy()


if __name__ == "__main__":
    unittest.main()
