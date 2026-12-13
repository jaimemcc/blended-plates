import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.figure import Figure
from PIL import Image

from stimuli import slider_viewer as viewer
from src import nutrition
from src.ternary_plot import draw_ternary_axes


class MacroTests(unittest.TestCase):
    def test_shared_calculations_and_gifs_do_not_import_gui(self):
        code = (
            "import sys; import src.nutrition, stimuli.make_gifs; "
            "assert 'tkinter' not in sys.modules; "
            "assert 'matplotlib' not in sys.modules"
        )
        result = subprocess.run(
            [sys.executable, "-c", code], cwd=Path(__file__).resolve().parents[1],
            text=True, capture_output=True, check=False,
        )
        self.assertEqual(result.returncode, 0, result.stderr)

    def setUp(self):
        self.macros = {
            "pasta": dict(zip(nutrition.MACRO_KEYS, (0.25, 0.01, 0.05))),
            "meat": dict(zip(nutrition.MACRO_KEYS, (0.0, 0.20, 0.20))),
        }

    def test_single_food_and_mixed_calorie_split(self):
        pasta = nutrition.calculate_blend_macros("pasta", 200, "meat", 0, self.macros)
        self.assertAlmostEqual(pasta[1], 100 * 0.01 / 0.31)

        mixed = nutrition.calculate_blend_macros("pasta", 200, "meat", 200, self.macros)
        pasta_grams = 200 / (4 * 0.25 + 9 * 0.01 + 4 * 0.05)
        meat_grams = 200 / (9 * 0.20 + 4 * 0.20)
        grams = (pasta_grams * 0.25, pasta_grams * 0.01 + meat_grams * 0.20,
                 pasta_grams * 0.05 + meat_grams * 0.20)
        for actual, expected in zip(mixed, grams):
            self.assertAlmostEqual(actual, 100 * expected / sum(grams))

    def test_invalid_or_missing_data_is_not_plotted(self):
        with self.assertRaises(ValueError):
            nutrition.calculate_blend_macros("unknown", 200, "meat", 0, self.macros)
        self.macros["pasta"]["fat_per_gram"] = float("nan")
        with self.assertRaises(ValueError):
            nutrition.calculate_blend_macros("pasta", 200, "meat", 0, self.macros)

    def test_ternary_vertices_labels_and_roundtrip(self):
        height = 50 * 3 ** 0.5
        samples = (
            ((100, 0, 0), (0, 0)),
            ((0, 100, 0), (100, 0)),
            ((0, 0, 100), (50, height)),
            ((20, 30, 50), (55, height / 2)),
        )
        for percentages, expected in samples:
            point = nutrition.ternary_xy(*percentages)
            for actual, wanted in zip(point, expected):
                self.assertAlmostEqual(actual, wanted)
            for actual, wanted in zip(nutrition.ternary_percentages(*point), percentages):
                self.assertAlmostEqual(actual, wanted)

        figure = Figure(figsize=(3.2, 3.2), dpi=100)
        canvas = FigureCanvasAgg(figure)
        figure.subplots_adjust(left=0.05, right=0.95, top=0.95, bottom=0.05)
        ax = figure.add_subplot(111)
        draw_ternary_axes(ax)
        self.assertEqual(
            {label.get_text() for label in ax.texts},
            {"100% carbs", "100% fat", "100% protein"},
        )
        canvas.draw()
        for label in ax.texts:
            bounds = label.get_window_extent(canvas.get_renderer())
            self.assertGreaterEqual(bounds.x0, 0)
            self.assertGreaterEqual(bounds.y0, 0)
            self.assertLessEqual(bounds.x1, figure.bbox.width)
            self.assertLessEqual(bounds.y1, figure.bbox.height)

    def test_viewer_uses_selected_foods_and_hides_unknown_sets(self):
        with tempfile.TemporaryDirectory() as root:
            for name in ("pilot_fusilli", "unknown"):
                folder = Path(root) / name
                folder.mkdir()
                Image.new("RGB", (20, 20)).save(folder / "meal0200_c200_p000.jpg")
                Image.new("RGB", (20, 20)).save(folder / "meal0200_c100_p100.jpg")
            app = viewer.Viewer(root)
            app.withdraw()
            try:
                self.assertEqual(app.carb_food_var.get(), "fusilli")
                self.assertEqual(app.protein_food_var.get(), "meatballs")
                expected = nutrition.calculate_blend_macros(
                    "fusilli", 200, "meatballs", 0, app.macros
                )
                x, y = app.ternary_scatter.get_offsets()[0]
                self.assertAlmostEqual(x, expected[1] + expected[2] / 2)
                self.assertAlmostEqual(y, expected[2] * 3 ** 0.5 / 2)
                app.step(-1)
                mixed = nutrition.calculate_blend_macros("fusilli", 100, "meatballs", 100, app.macros)
                x, y = app.ternary_scatter.get_offsets()[0]
                self.assertAlmostEqual(x, mixed[1] + mixed[2] / 2)
                self.assertAlmostEqual(y, mixed[2] * 3 ** 0.5 / 2)
                app.set_var.set("unknown")
                app.on_set_change()
                self.assertIn("Plot unavailable", app.macro_status.cget("text"))
                self.assertFalse(app.ternary_canvas.get_tk_widget().winfo_manager())
                app.carb_food_var.set("fries")
                app.protein_food_var.set("chicken")
                app.on_food_change(None)
                self.assertIn("estimated", app.macro_status.cget("text"))
                self.assertEqual(app.ternary_canvas.get_tk_widget().winfo_manager(), "pack")
                app.set_var.set("pilot_fusilli")
                app.on_set_change()
                app.set_var.set("unknown")
                app.on_set_change()
                self.assertEqual((app.carb_food_var.get(), app.protein_food_var.get()),
                                 ("fries", "chicken"))
            finally:
                app.destroy()

    def test_large_meal_keeps_plot_and_slider_visible_when_resized(self):
        with tempfile.TemporaryDirectory() as root:
            folder = Path(root) / "pilot_fusilli"
            folder.mkdir()
            Image.new("RGB", (1800, 1200)).save(folder / "meal0200_c200_p000.jpg")
            app = viewer.Viewer(root)
            app.attributes("-alpha", 0.0)
            try:
                app.update()
                self.assertLessEqual(app.winfo_width(), app.winfo_screenwidth())
                self.assertLessEqual(app.winfo_height(), app.winfo_screenheight())
                widths = []
                for size in ("1024x768", "1280x720", "1024x768"):
                    app.geometry(size + "+0+0")
                    app.update()
                    canvas = app.ternary_canvas.get_tk_widget()
                    controls = [app.slider, app.ternary_frame, canvas,
                                app.total_combo, app.macro_status]
                    controls += [child for row in app.ternary_frame.winfo_children()
                                 for child in row.winfo_children()
                                 if child.winfo_class() == "TCombobox"]
                    self.assertEqual(len(controls), 7)
                    for widget in controls:
                        parent = widget.master
                        x = widget.winfo_rootx() - parent.winfo_rootx()
                        y = widget.winfo_rooty() - parent.winfo_rooty()
                        self.assertGreaterEqual(x, 0)
                        self.assertGreaterEqual(y, 0)
                        self.assertLessEqual(x + widget.winfo_width(), parent.winfo_width())
                        self.assertLessEqual(y + widget.winfo_height(), parent.winfo_height())
                    self.assertGreaterEqual(canvas.winfo_width(), 320)
                    self.assertGreaterEqual(canvas.winfo_height(), 320)
                    self.assertLessEqual(app.photo.width(), app.image_label.winfo_width())
                    self.assertLessEqual(app.photo.height(), app.image_label.winfo_height())
                    widths.append(app.photo.width())
                self.assertGreater(widths[1], widths[0])
                self.assertEqual(widths[2], widths[0])
            finally:
                app.destroy()


if __name__ == "__main__":
    unittest.main()
