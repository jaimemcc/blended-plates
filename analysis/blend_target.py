"""Explore selected blends and their least-squares target in ternary space."""

import csv
import itertools
from pathlib import Path
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure
import numpy as np

from analysis.blend_ternary import COLORS, PAIRS, blend_point
from src.nutrition import load_macronutrients, ternary_percentages
from src.ternary_plot import draw_ternary_axes


TRIANGLE = np.array([[0.0, 0.0], [100.0, 0.0], [50.0, 50.0 * np.sqrt(3)]])
MACRO_COLUMNS = ("carbs_per_gram", "fat_per_gram", "protein_per_gram")


def load_grouped_foods(path):
    """Load foods and cross-group pairs from a grouped macronutrient CSV."""
    macros = {}
    groups = {"A": [], "B": []}
    with open(path, newline="", encoding="utf-8-sig") as file:
        reader = csv.DictReader(file)
        required = {"food", "group", *MACRO_COLUMNS}
        if reader.fieldnames is None or not required.issubset(reader.fieldnames):
            raise ValueError("CSV must have food, group, and carbs_per_gram, "
                             "fat_per_gram, protein_per_gram columns.")
        for line, row in enumerate(reader, start=2):
            food = (row.get("food") or "").strip()
            group = (row.get("group") or "").strip().upper()
            if not food or food in macros:
                raise ValueError(f"Row {line}: food name is empty or duplicated.")
            if group not in groups:
                raise ValueError(f"Row {line}: group must be A or B.")
            try:
                values = {key: float(row.get(key) or "") for key in MACRO_COLUMNS}
            except ValueError as exc:
                raise ValueError(f"Row {line}: all macronutrients must be numbers.") from exc
            macros[food] = values
            groups[group].append(food)
    if not groups["A"] or not groups["B"]:
        raise ValueError("CSV must contain at least one food in each of groups A and B.")
    return macros, tuple(itertools.product(groups["A"], groups["B"]))


def make_rails(macros, pairs):
    """Validate all pairings and return their endpoint coordinates."""
    rails = {}
    for pair in pairs:
        start = np.asarray(blend_point(macros, pair, 0))
        end = np.asarray(blend_point(macros, pair, 1))
        if np.linalg.norm(end - start) < 1e-10:
            raise ValueError(f"Cannot create a rail for {pair[0]} + {pair[1]}: "
                             "the foods have identical macro composition")
        rails[pair] = (start, end)
    return rails


def rail_fraction(point, start, end):
    """Project a point onto a meal rail, clamping to its endpoints."""
    direction = end - start
    return float(np.clip(np.dot(point - start, direction) / np.dot(direction, direction), 0, 1))


def perpendicular_segment(start, end, fraction):
    """Clip the perpendicular through a rail selection to the ternary triangle."""
    direction = end - start
    normal = direction / np.linalg.norm(direction)
    point = start + fraction * direction
    offsets = (TRIANGLE - point) @ normal
    intersections = []
    for i in range(3):
        j = (i + 1) % 3
        if abs(offsets[i]) < 1e-10:
            intersections.append(TRIANGLE[i])
        if offsets[i] * offsets[j] < -1e-20:
            t = offsets[i] / (offsets[i] - offsets[j])
            intersections.append(TRIANGLE[i] + t * (TRIANGLE[j] - TRIANGLE[i]))
    return np.asarray(intersections).reshape(-1, 2)


def find_target(rails):
    """Minimize squared distances to perpendiculars within the triangle.

    Return None when the lines do not determine a unique point.
    """
    if len(rails) < 2:
        return None
    normals, offsets = [], []
    for start, end, fraction in rails:
        direction = end - start
        normal = direction / np.linalg.norm(direction)
        normals.append(normal)
        offsets.append(np.dot(normal, start + fraction * direction))
    matrix = np.asarray(normals)
    offsets = np.asarray(offsets)
    target, _, rank, _ = np.linalg.lstsq(matrix, offsets, rcond=None)
    if rank < 2:
        return None

    x, y = target
    if y >= 0 and x >= y / np.sqrt(3) and x <= 100 - y / np.sqrt(3):
        return target

    candidates = []
    for start, end in zip(TRIANGLE, np.roll(TRIANGLE, -1, axis=0)):
        direction = end - start
        projected = matrix @ direction
        denominator = np.dot(projected, projected)
        fraction = (np.clip(np.dot(projected, offsets - matrix @ start) / denominator, 0, 1)
                    if denominator > 0 else 0)
        candidates.append(start + fraction * direction)
    return min(candidates, key=lambda point: np.linalg.norm(matrix @ point - offsets))


class TargetFigure(tk.Tk):
    def __init__(self, macros):
        rails = make_rails(macros, PAIRS)

        super().__init__()
        self.title("Blended plates: selected blends and target")
        self.geometry(f"{min(1100, self.winfo_screenwidth() - 40)}x"
                      f"{min(800, self.winfo_screenheight() - 100)}")
        self.dragging = None

        controls = ttk.Frame(self, padding=10)
        controls.pack(side="right", fill="y")
        self.load_button = ttk.Button(controls, text="Load foods CSV...", command=self.choose_csv)
        self.load_button.pack(anchor="w")
        self.file_info = ttk.Label(controls, text="Using: macronutrients.csv", wraplength=220)
        self.file_info.pack(anchor="w", pady=(2, 8))
        ttk.Label(controls, text="Show     Select pairing").pack(anchor="w")
        pair_container = ttk.Frame(controls)
        pair_container.pack(fill="both")
        pair_view = ttk.Frame(pair_container)
        pair_view.pack(side="left", fill="both", expand=True)
        self.pair_canvas = tk.Canvas(pair_view, width=220, height=210,
                                     highlightthickness=0)
        scrollbar = ttk.Scrollbar(pair_container, orient="vertical",
                                  command=self.pair_canvas.yview)
        self.pair_canvas.pack(side="top", fill="both", expand=True)
        horizontal = ttk.Scrollbar(pair_view, orient="horizontal",
                                   command=self.pair_canvas.xview)
        horizontal.pack(side="bottom", fill="x")
        self.pair_canvas.configure(yscrollcommand=scrollbar.set, xscrollcommand=horizontal.set)
        scrollbar.pack(side="right", fill="y")
        self.pair_rows = ttk.Frame(self.pair_canvas)
        self.pair_canvas.create_window((0, 0), window=self.pair_rows, anchor="nw")
        self.pair_rows.bind("<Configure>", lambda event: self.pair_canvas.configure(
            scrollregion=self.pair_canvas.bbox("all")
        ))
        self.enabled = {}
        self.checks = {}
        self.active = tk.StringVar(value=str(0))
        self.radios = {}

        self.figure = Figure(figsize=(7, 6), dpi=100)
        self.figure.subplots_adjust(left=0.1, right=0.9, bottom=0.08, top=0.95)
        self.ax = self.figure.add_subplot(111)
        draw_ternary_axes(self.ax)
        self.lines, self.markers, self.perpendiculars = {}, {}, {}
        self.food_labels = {}

        ttk.Separator(controls).pack(fill="x", pady=8)
        self.show_perpendiculars = tk.BooleanVar(value=True)
        self.perpendicular_check = ttk.Checkbutton(
            controls, text="Show perpendicular lines", variable=self.show_perpendiculars,
            command=self.update_plot
        )
        self.perpendicular_check.pack(anchor="w")
        self.show_labels = tk.BooleanVar(value=True)
        self.label_check = ttk.Checkbutton(
            controls, text="Show food labels", variable=self.show_labels,
            command=self.update_plot
        )
        self.label_check.pack(anchor="w")
        self.selection_info = ttk.Label(controls, wraplength=220, justify="left")
        self.selection_info.pack(anchor="w", pady=(8, 0))
        self.status = ttk.Label(controls, wraplength=220, justify="left")
        self.status.pack(anchor="w", pady=(8, 0))
        ttk.Label(controls, text="Drag a dot along its rail or drag the target star. "
                  "Use the radio buttons to select overlapping dots; hold Shift to "
                  "drag a dot under the star.\n\n"
                  "Percentages are by macro energy, using values from the CSV.", wraplength=220,
                  justify="left").pack(anchor="w", pady=(10, 0))

        self.target, = self.ax.plot([], [], marker="*", color="black", markersize=15,
                                    linestyle="none", zorder=7)
        self.canvas = FigureCanvasTkAgg(self.figure, master=self)
        self.canvas.get_tk_widget().pack(side="left", fill="both", expand=True)
        self.canvas.mpl_connect("button_press_event", self.on_press)
        self.canvas.mpl_connect("motion_notify_event", self.on_motion)
        self.canvas.mpl_connect("button_release_event", self.on_release)
        self.set_rails(rails)

    def choose_csv(self):
        path = filedialog.askopenfilename(
            parent=self, title="Load foods CSV",
            filetypes=[("CSV files", "*.csv"), ("All files", "*.*")]
        )
        if path:
            try:
                self.load_csv(path)
            except (OSError, UnicodeError, csv.Error, ValueError) as exc:
                messagebox.showerror("Cannot load foods CSV", str(exc), parent=self)

    def load_csv(self, path):
        macros, pairs = load_grouped_foods(path)
        rails = make_rails(macros, pairs)
        self.set_rails(rails)
        self.file_info.configure(text=f"Using: {Path(path).name}")

    def set_rails(self, rails):
        for artists in (self.lines, self.markers, self.perpendiculars, self.food_labels):
            for artist in artists.values():
                artist.remove()
            artists.clear()
        for row in self.pair_rows.winfo_children():
            row.destroy()
        self.enabled.clear()
        self.checks.clear()
        self.radios.clear()
        self.rails = rails
        self.pairs = tuple(rails)
        self.fractions = {pair: 0.5 for pair in self.pairs}
        self.active.set("0")
        self.dragging = None
        self.pair_canvas.yview_moveto(0)
        for index, pair in enumerate(self.pairs):
            color = COLORS[index % len(COLORS)]
            start, end = self.rails[pair]
            self.lines[pair], = self.ax.plot(*zip(start, end), color=color, linewidth=2)
            self.markers[pair], = self.ax.plot([], [], "o", color=color, markersize=7,
                                              markeredgecolor="black", zorder=5)
            self.perpendiculars[pair], = self.ax.plot([], [], "--", color=color,
                                                      alpha=0.7, linewidth=1.2)
            row = ttk.Frame(self.pair_rows)
            row.pack(anchor="w")
            var = tk.BooleanVar(value=True)
            self.enabled[pair] = var
            check = ttk.Checkbutton(row, variable=var, command=self.update_plot)
            check.pack(side="left")
            self.checks[pair] = check
            radio = ttk.Radiobutton(row, text=f"{pair[0]} + {pair[1]}",
                                    variable=self.active, value=str(index),
                                    command=self.update_plot)
            radio.pack(side="left")
            self.radios[pair] = radio
            tk.Frame(row, background=color, width=14, height=5).pack(side="left", padx=4)
            for food, point in ((pair[1], start), (pair[0], end)):
                if food not in self.food_labels:
                    offset = (3, -11) if food == "potatoes" else (3, 5)
                    self.food_labels[food] = self.ax.annotate(
                        food, xy=point, xytext=offset, textcoords="offset points",
                        fontsize=8, color="#444444", zorder=4,
                        bbox={"facecolor": "white", "edgecolor": "none",
                              "alpha": 0.7, "pad": 0.5}
                    )
        self.update_plot()

    def update_plot(self):
        active = self.pairs[int(self.active.get())]
        selected_rails = []
        for pair in self.pairs:
            enabled = self.enabled[pair].get()
            start, end = self.rails[pair]
            fraction = self.fractions[pair]
            point = start + fraction * (end - start)
            self.lines[pair].set_visible(enabled)
            marker = self.markers[pair]
            marker.set_visible(enabled)
            marker.set_data([point[0]], [point[1]])
            marker.set_markersize(10 if pair == active else 7)
            marker.set_zorder(6 if pair == active else 5)
            segment = perpendicular_segment(start, end, fraction)
            line = self.perpendiculars[pair]
            line.set_data(segment[:, 0], segment[:, 1])
            line.set_visible(enabled and self.show_perpendiculars.get())
            if enabled:
                selected_rails.append((start, end, fraction))

        for food, label in self.food_labels.items():
            label.set_visible(self.show_labels.get() and
                              any(self.enabled[pair].get() for pair in self.pairs if food in pair))

        self.selection_info.configure(
            text=f"{active[0]} + {active[1]}: "
                 f"{100 * self.fractions[active]:.1f}% {active[0]} calories"
                 + ("" if self.enabled[active].get() else " (hidden)")
        )
        target = find_target(selected_rails)
        self.target.set_visible(target is not None)
        if target is None:
            self.status.configure(text="Target needs at least two non-parallel enabled rails.")
        else:
            self.target.set_data([target[0]], [target[1]])
            carbs, fat, protein = ternary_percentages(*target)
            self.status.configure(text=f"Target: {carbs:.1f}% carbs, {fat:.1f}% fat, "
                                       f"{protein:.1f}% protein")
        self.canvas.draw_idle()

    def on_press(self, event):
        if event.inaxes != self.ax or event.button != 1:
            return
        if self.target.get_visible() and "shift" not in (event.key or ""):
            point = [self.target.get_xdata()[0], self.target.get_ydata()[0]]
            if np.linalg.norm(self.ax.transData.transform(point) - [event.x, event.y]) <= 8:
                self.dragging = "target"
                return
        active = self.pairs[int(self.active.get())]
        hits = []
        for pair in self.pairs:
            if self.enabled[pair].get():
                start, end = self.rails[pair]
                point = start + self.fractions[pair] * (end - start)
                distance = np.linalg.norm(self.ax.transData.transform(point) - [event.x, event.y])
                if distance <= 10:
                    hits.append((distance, pair != active, pair))
        if hits:
            # Prefer the explicitly selected marker when markers overlap.
            active_hits = [hit for hit in hits if hit[2] == active]
            self.dragging = active if active_hits else min(hits)[2]
            self.active.set(str(self.pairs.index(self.dragging)))
            self.update_plot()

    def on_motion(self, event):
        if (self.dragging is None or event.inaxes != self.ax
                or event.xdata is None or event.ydata is None):
            return
        point = np.array([event.xdata, event.ydata])
        if self.dragging == "target":
            for pair in self.pairs:
                if self.enabled[pair].get():
                    start, end = self.rails[pair]
                    self.fractions[pair] = rail_fraction(point, start, end)
        else:
            start, end = self.rails[self.dragging]
            self.fractions[self.dragging] = rail_fraction(point, start, end)
        self.update_plot()

    def on_release(self, event):
        self.dragging = None


def main():
    csv_path = Path(__file__).resolve().parent.parent / "data" / "macronutrients.csv"
    macros = load_macronutrients(csv_path)
    try:
        app = TargetFigure(macros)
    except ValueError as exc:
        raise SystemExit(f"Cannot create target plot: {exc}") from exc
    app.mainloop()


if __name__ == "__main__":
    main()
