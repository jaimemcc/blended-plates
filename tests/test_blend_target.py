import csv
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import numpy as np
from matplotlib.backend_bases import MouseEvent

from analysis import blend_target as plot
from src.nutrition import load_macronutrients


class TargetGeometryTests(unittest.TestCase):
    def test_example_foods_cover_all_two_macro_combinations(self):
        path = Path(__file__).resolve().parents[1] / "data" / "two_macro_foods.csv"
        macros, pairs = plot.load_grouped_foods(path)
        self.assertEqual(len(macros), 6)
        self.assertEqual(len(pairs), 9)
        combinations = [tuple(key for key, value in values.items() if value > 0)
                        for values in macros.values()]
        self.assertTrue(all(len(combo) == 2 for combo in combinations))
        self.assertEqual(len(set(combinations)), 3)
        self.assertTrue(all(combinations.count(combo) == 2 for combo in set(combinations)))
        self.assertEqual(len(plot.make_rails(macros, pairs)), 9)

    def test_projection_clamps_to_rail(self):
        start, end = np.array([0., 0.]), np.array([10., 0.])
        self.assertAlmostEqual(plot.rail_fraction(np.array([3., 20.]), start, end), 0.3)
        self.assertEqual(plot.rail_fraction(np.array([-5., 0.]), start, end), 0)
        self.assertEqual(plot.rail_fraction(np.array([15., 0.]), start, end), 1)

    def test_perpendicular_is_clipped_and_passes_through_selection(self):
        start, end = np.array([0., 0.]), np.array([100., 0.])
        segment = plot.perpendicular_segment(start, end, 0.5)
        np.testing.assert_allclose(segment, [[50, 0], [50, 50 * np.sqrt(3)]])
        edge = plot.perpendicular_segment(start, end, 0)
        np.testing.assert_allclose(edge, [[0, 0]])

    def test_target_is_least_squares_intersection_and_uses_every_line(self):
        rails = [
            (np.array([0., 0.]), np.array([100., 0.]), 0.2),
            (np.array([0., 0.]), np.array([100., 0.]), 0.4),
            (np.array([0., 0.]), np.array([0., 100.]), 0.1),
        ]
        np.testing.assert_allclose(plot.find_target(rails), [30, 10])
        self.assertIsNone(plot.find_target([]))
        self.assertIsNone(plot.find_target(rails[:1]))
        self.assertIsNone(plot.find_target(rails[:2]))

    def test_target_minimizes_on_triangle_boundary(self):
        rails = [
            (np.array([0., 0.]), np.array([100., 0.]), 0.9),
            (np.array([0., 0.]), np.array([0., 100.]), 0.7),
        ]
        normal = np.array([1., 1 / np.sqrt(3)])
        unconstrained = np.array([90., 70.])
        expected = unconstrained - ((np.dot(normal, unconstrained) - 100)
                                    / np.dot(normal, normal)) * normal
        np.testing.assert_allclose(plot.find_target(rails), expected)


class TargetFigureTests(unittest.TestCase):
    def test_target_status_uses_new_vertex_orientation(self):
        macros = load_macronutrients(Path(__file__).resolve().parents[1] / "data" / "macronutrients.csv")
        app = plot.TargetFigure(macros)
        try:
            y = 10 * np.sqrt(3)
            app.set_rails({
                ("a", "b"): (np.array([0., y]), np.array([100., y])),
                ("c", "b"): (np.array([50., 0.]), np.array([50., 2 * y])),
            })
            self.assertEqual(app.status.cget("text"),
                             "Target: 40.0% carbs, 40.0% fat, 20.0% protein")
        finally:
            app.update_idletasks()
            app.destroy()

    def test_load_new_foods_rebuilds_and_invalid_file_preserves_current_figure(self):
        root = Path(__file__).resolve().parents[1]
        app = plot.TargetFigure(load_macronutrients(root / "data" / "macronutrients.csv"))
        app.attributes("-alpha", 0.0)
        try:
            app.fractions[plot.PAIRS[0]] = 0.2
            app.show_labels.set(False)
            app.load_csv(root / "data" / "two_macro_foods.csv")
            self.assertEqual(len(app.pairs), 9)
            self.assertEqual(set(app.food_labels), {food for pair in app.pairs for food in pair})
            self.assertTrue(all(value == 0.5 for value in app.fractions.values()))
            self.assertTrue(all(not label.get_visible() for label in app.food_labels.values()))
            self.assertIn("two_macro_foods.csv", app.file_info.cget("text"))
            self.assertTrue(app.target.get_visible())
            app.update()
            app.canvas.draw()
            old_pairs = app.pairs
            old_target = (app.target.get_xdata()[0], app.target.get_ydata()[0])
            with tempfile.TemporaryDirectory() as directory:
                path = Path(directory) / "invalid.csv"
                path.write_text("food,group,carbs_per_gram,fat_per_gram,protein_per_gram\n"
                                "one,A,0.2,0.1,0\n"
                                "two,B,-1,0.1,0\n", encoding="utf-8")
                with patch.object(plot.filedialog, "askopenfilename", return_value=str(path)):
                    with patch.object(plot.messagebox, "showerror") as error:
                        app.choose_csv()
                        error.assert_called_once()
                self.assertEqual(app.pairs, old_pairs)
                self.assertEqual((app.target.get_xdata()[0], app.target.get_ydata()[0]),
                                 old_target)
                self.assertIn("two_macro_foods.csv", app.file_info.cget("text"))
            pair = app.pairs[0]
            start, end = app.rails[pair]
            x, y = app.ax.transData.transform((start + end) / 2)
            app.canvas.callbacks.process(
                "button_press_event", MouseEvent("button_press_event", app.canvas, x, y,
                                                  button=1, key="shift")
            )
            point = start + 0.8 * (end - start)
            x, y = app.ax.transData.transform(point)
            app.canvas.callbacks.process(
                "motion_notify_event", MouseEvent("motion_notify_event", app.canvas, x, y, button=1)
            )
            self.assertAlmostEqual(app.fractions[pair], 0.8, delta=0.01)
        finally:
            app.update_idletasks()
            app.destroy()

    def test_csv_validation_and_more_than_nine_pairings(self):
        root = Path(__file__).resolve().parents[1]
        app = plot.TargetFigure(load_macronutrients(root / "data" / "macronutrients.csv"))
        try:
            with tempfile.TemporaryDirectory() as directory:
                path = Path(directory) / "foods.csv"
                header = ["food", "group", *plot.MACRO_COLUMNS]
                rows = [
                    ["a1", "A", .1, .1, 0], ["a2", "A", .2, .1, 0],
                    ["a3", "A", .3, .1, 0], ["a4", "A", .4, .1, 0],
                    ["b1", "B", 0, .1, .1], ["b2", "B", 0, .1, .2],
                    ["b3", "B", 0, .1, .3],
                ]
                with path.open("w", newline="", encoding="utf-8") as file:
                    writer = csv.writer(file)
                    writer.writerow(header)
                    writer.writerows(rows)
                app.load_csv(path)
                self.assertEqual(len(app.pairs), 12)
                self.assertEqual(len(app.lines), 12)
                self.assertEqual(len(app.checks), 12)
                app.pair_canvas.yview_moveto(1)
                app.checks[app.pairs[-1]].invoke()
                self.assertFalse(app.lines[app.pairs[-1]].get_visible())
                for content in (
                    "food,group\nx,A\n",
                    "food,group,carbs_per_gram,fat_per_gram,protein_per_gram\n"
                    "x,A,0.1,0.1,0\nx,B,0.1,0.2,0\n",
                    "food,group,carbs_per_gram,fat_per_gram,protein_per_gram\n"
                    "x,A,0.1,0.1,0\ny,B,0.2,0.2,0\n",
                ):
                    path.write_text(content, encoding="utf-8")
                    with self.assertRaises(ValueError):
                        app.load_csv(path)
                    self.assertEqual(len(app.pairs), 12)
        finally:
            app.update_idletasks()
            app.destroy()

    def test_food_labels_follow_visibility_and_pair_selection(self):
        macros = load_macronutrients(Path(__file__).resolve().parents[1] / "data" / "macronutrients.csv")
        app = plot.TargetFigure(macros)
        try:
            self.assertEqual(set(app.food_labels), {food for pair in plot.PAIRS for food in pair})
            for food, label in app.food_labels.items():
                pair = next(pair for pair in plot.PAIRS if food in pair)
                expected = app.rails[pair][1 if food == pair[0] else 0]
                np.testing.assert_allclose(label.xy, expected)
                self.assertTrue(label.get_visible())
            app.label_check.invoke()
            self.assertTrue(all(not label.get_visible() for label in app.food_labels.values()))
            app.label_check.invoke()
            for pair in plot.PAIRS:
                app.enabled[pair].set(pair == plot.PAIRS[0])
            app.update_plot()
            for food, label in app.food_labels.items():
                self.assertEqual(label.get_visible(), food in plot.PAIRS[0])
        finally:
            app.update_idletasks()
            app.destroy()

    def test_drag_target_projects_enabled_blends_and_recalculates(self):
        macros = load_macronutrients(Path(__file__).resolve().parents[1] / "data" / "macronutrients.csv")
        app = plot.TargetFigure(macros)
        app.attributes("-alpha", 0.0)
        try:
            hidden = plot.PAIRS[0]
            app.checks[hidden].invoke()
            hidden_fraction = app.fractions[hidden]
            app.update()
            app.canvas.draw()
            initial_target = [app.target.get_xdata()[0], app.target.get_ydata()[0]]
            x, y = app.ax.transData.transform(initial_target)
            app.canvas.callbacks.process(
                "button_press_event", MouseEvent("button_press_event", app.canvas, x, y, button=1)
            )
            self.assertEqual(app.dragging, "target")
            point = np.array([10., 70.])
            x, y = app.ax.transData.transform(point)
            motion = MouseEvent("motion_notify_event", app.canvas, x, y, button=1)
            app.canvas.callbacks.process("motion_notify_event", motion)
            actual_point = np.array([motion.xdata, motion.ydata])
            expected_rails = []
            for pair in plot.PAIRS[1:]:
                start, end = app.rails[pair]
                expected = plot.rail_fraction(actual_point, start, end)
                self.assertAlmostEqual(app.fractions[pair], expected)
                expected_rails.append((start, end, expected))
            self.assertTrue(any(fraction in (0, 1) for _, _, fraction in expected_rails))
            self.assertEqual(app.fractions[hidden], hidden_fraction)
            np.testing.assert_allclose(
                [app.target.get_xdata()[0], app.target.get_ydata()[0]],
                plot.find_target(expected_rails)
            )
            app.canvas.callbacks.process(
                "button_release_event", MouseEvent("button_release_event", app.canvas, x, y, button=1)
            )
            self.assertIsNone(app.dragging)
        finally:
            app.update_idletasks()
            app.destroy()

    def test_shift_drag_selects_marker_under_target(self):
        macros = load_macronutrients(Path(__file__).resolve().parents[1] / "data" / "macronutrients.csv")
        app = plot.TargetFigure(macros)
        app.attributes("-alpha", 0.0)
        try:
            selected = (plot.PAIRS[0], plot.PAIRS[3])
            for pair in plot.PAIRS:
                app.enabled[pair].set(pair in selected)
                app.fractions[pair] = 0
            app.update_plot()
            app.update()
            app.canvas.draw()
            x, y = app.ax.transData.transform(app.rails[selected[0]][0])
            app.canvas.callbacks.process(
                "button_press_event",
                MouseEvent("button_press_event", app.canvas, x, y, button=1, key="shift")
            )
            self.assertEqual(app.dragging, selected[0])
            destination = app.rails[selected[0]][0] * 0.7 + app.rails[selected[0]][1] * 0.3
            x, y = app.ax.transData.transform(destination)
            app.canvas.callbacks.process(
                "motion_notify_event", MouseEvent("motion_notify_event", app.canvas, x, y, button=1)
            )
            self.assertAlmostEqual(app.fractions[selected[0]], 0.3, delta=0.01)
            self.assertEqual(app.fractions[selected[1]], 0)
        finally:
            app.update_idletasks()
            app.destroy()

    def test_drag_visibility_and_target_updates(self):
        macros = load_macronutrients(Path(__file__).resolve().parents[1] / "data" / "macronutrients.csv")
        app = plot.TargetFigure(macros)
        app.attributes("-alpha", 0.0)
        try:
            app.update()
            app.canvas.draw()
            pair = plot.PAIRS[0]
            start, end = app.rails[pair]
            point = (start + end) / 2
            x, y = app.ax.transData.transform(point)
            app.canvas.callbacks.process(
                "button_press_event", MouseEvent("button_press_event", app.canvas, x, y, button=1)
            )
            point = start + 0.8 * (end - start)
            x, y = app.ax.transData.transform(point)
            app.canvas.callbacks.process(
                "motion_notify_event", MouseEvent("motion_notify_event", app.canvas, x, y, button=1)
            )
            app.canvas.callbacks.process(
                "button_release_event", MouseEvent("button_release_event", app.canvas, x, y, button=1)
            )
            self.assertAlmostEqual(app.fractions[pair], 0.8, delta=0.01)
            self.assertIsNone(app.dragging)
            self.assertTrue(app.target.get_visible())
            target_before = np.array([app.target.get_xdata()[0], app.target.get_ydata()[0]])
            app.perpendicular_check.invoke()
            self.assertFalse(app.perpendiculars[pair].get_visible())
            np.testing.assert_allclose(
                [app.target.get_xdata()[0], app.target.get_ydata()[0]], target_before
            )
            app.checks[pair].invoke()
            self.assertFalse(app.lines[pair].get_visible())
            self.assertFalse(app.markers[pair].get_visible())
            self.assertFalse(np.allclose(
                [app.target.get_xdata()[0], app.target.get_ydata()[0]], target_before
            ))
            for var in app.enabled.values():
                var.set(False)
            app.update_plot()
            self.assertFalse(app.target.get_visible())
            self.assertIn("at least two", app.status.cget("text"))
        finally:
            app.update_idletasks()
            app.destroy()


if __name__ == "__main__":
    unittest.main()
