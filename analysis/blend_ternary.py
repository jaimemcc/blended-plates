"""Interactive comparison of the nine carb/protein pairings."""

import itertools
from pathlib import Path
import tkinter as tk
from tkinter import ttk

from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure
from matplotlib.patches import Polygon
import numpy as np

from src.nutrition import (
    KCAL_PER_GRAM,
    calculate_blend_macros,
    load_macronutrients,
    ternary_xy,
)
from src.ternary_plot import draw_ternary_axes


CARBS = ("fries", "fusilli", "potatoes")
PROTEINS = ("chicken", "meatballs", "fishfingers")
PAIRS = tuple(itertools.product(CARBS, PROTEINS))
COLORS = ("#1f77b4", "#ff7f0e", "#2ca02c", "#d62728", "#9467bd",
          "#8c564b", "#e377c2", "#7f7f7f", "#bcbd22")


def blend_point(macros, pair, carb_fraction):
    """Return energy-percentage coordinates for a fixed-energy meal."""
    if not 0 <= carb_fraction <= 1:
        raise ValueError("Carb fraction must be between 0 and 1")
    carb, protein = pair
    mass_percentages = calculate_blend_macros(
        carb, 100 * carb_fraction, protein, 100 * (1 - carb_fraction), macros
    )
    energy = [mass * factor for mass, factor in zip(mass_percentages, KCAL_PER_GRAM)]
    return ternary_xy(*(100 * value / sum(energy) for value in energy))


def region_points(macros, pairs, extent):
    """Return endpoints of each enabled segment at an extent from 50 to 100."""
    if not 50 <= extent <= 100:
        raise ValueError("Extent must be between 50 and 100")
    low, high = 1 - extent / 100, extent / 100
    return [blend_point(macros, pair, fraction)
            for pair in pairs for fraction in (low, high)]


def convex_hull(points):
    """Return the boundary in order, or fewer than three points for zero area."""
    points = sorted(set(points))
    if len(points) < 3:
        return points

    def cross(origin, a, b):
        return ((a[0] - origin[0]) * (b[1] - origin[1])
                - (a[1] - origin[1]) * (b[0] - origin[0]))

    lower = []
    for point in points:
        while len(lower) >= 2 and cross(lower[-2], lower[-1], point) <= 1e-10:
            lower.pop()
        lower.append(point)
    upper = []
    for point in reversed(points):
        while len(upper) >= 2 and cross(upper[-2], upper[-1], point) <= 1e-10:
            upper.pop()
        upper.append(point)
    return lower[:-1] + upper[:-1]


def average_region(segments):
    """Return possible equal-weight means of one point from each segment."""
    if not segments:
        return []
    means = (
        (sum(point[0] for point in choices) / len(segments),
         sum(point[1] for point in choices) / len(segments))
        for choices in itertools.product(*segments)
    )
    return convex_hull(means)


class BlendFigure(tk.Tk):
    def __init__(self, macros):
        for pair in PAIRS:
            blend_point(macros, pair, 0.5)
        super().__init__()
        self.macros = macros
        self.title("Blended plates: macronutrient combinations")
        self.geometry(f"{min(1100, self.winfo_screenwidth() - 40)}x"
                      f"{min(800, self.winfo_screenheight() - 100)}")

        controls = ttk.Frame(self, padding=10)
        controls.pack(side="right", fill="y")
        ttk.Label(controls, text="Show pairings:").pack(anchor="w")
        self.pair_vars = {}
        self.pair_checks = {}

        self.figure = Figure(figsize=(7, 6), dpi=100)
        self.figure.subplots_adjust(left=0.1, right=0.9, bottom=0.08, top=0.95)
        self.ax = self.figure.add_subplot(111)
        draw_ternary_axes(self.ax)
        self.lines = {}
        for pair, color in zip(PAIRS, COLORS):
            start = blend_point(macros, pair, 0)
            end = blend_point(macros, pair, 1)
            line, = self.ax.plot([start[0], end[0]], [start[1], end[1]],
                                 color=color, linewidth=2)
            self.lines[pair] = line
            row = ttk.Frame(controls)
            row.pack(anchor="w")
            tk.Frame(row, background=color, width=14, height=4).pack(side="left", padx=(0, 4))
            var = tk.BooleanVar(value=True)
            self.pair_vars[pair] = var
            check = ttk.Checkbutton(row, text=f"{pair[0]} + {pair[1]}", variable=var,
                                    command=self.update_plot)
            check.pack(side="left")
            self.pair_checks[pair] = check

        ttk.Separator(controls).pack(fill="x", pady=8)
        self.show_region = tk.BooleanVar(value=True)
        self.region_check = ttk.Checkbutton(
            controls, text="Blue: pairing envelope", variable=self.show_region,
            command=self.update_plot
        )
        self.region_check.pack(anchor="w")
        self.show_average = tk.BooleanVar(value=True)
        self.average_check = ttk.Checkbutton(
            controls, text="Orange: average-choice range", variable=self.show_average,
            command=self.update_plot
        )
        self.average_check.pack(anchor="w")
        self.extent = tk.IntVar(value=100)
        ttk.Label(controls, text="Blend scale:").pack(anchor="w", pady=(8, 0))
        self.extent_scale = tk.Scale(controls, from_=50, to=100, orient="horizontal",
                                     length=200, variable=self.extent, command=self.update_plot)
        self.extent_scale.pack(anchor="w")
        self.scale_info = ttk.Label(controls, wraplength=220, justify="left")
        self.scale_info.pack(anchor="w")
        self.status = ttk.Label(controls, wraplength=220, justify="left")
        self.status.pack(anchor="w", pady=(10, 0))
        self.note = ttk.Label(controls, text="Percentages are by macro energy.\n"
                              "Values are estimates from the CSV.", wraplength=220,
                              justify="left")
        self.note.pack(anchor="w", pady=(10, 0))

        self.polygon = Polygon([(0, 0)] * 3, closed=True, facecolor="#4c78a8",
                               edgecolor="#315576", alpha=0.2, visible=False, zorder=0)
        self.ax.add_patch(self.polygon)
        self.boundaries = self.ax.scatter([], [], s=22, color="#315576", zorder=4)
        self.average_polygon = Polygon(
            [(0, 0)] * 3, closed=True, facecolor="#e87500",
            edgecolor="none", alpha=0.35, visible=False, zorder=3
        )
        self.ax.add_patch(self.average_polygon)
        self.average_outline, = self.ax.plot([], [], color="#a64300", linewidth=2,
                                             zorder=6)
        self.canvas = FigureCanvasTkAgg(self.figure, master=self)
        self.canvas.get_tk_widget().pack(side="left", fill="both", expand=True)
        self.update_plot()

    def update_plot(self, event=None):
        selected = [pair for pair, var in self.pair_vars.items() if var.get()]
        for pair, line in self.lines.items():
            line.set_visible(self.pair_vars[pair].get())

        extent = self.extent.get()
        self.scale_info.configure(text=f"{100 - extent}-{extent}% carb-side calories\n"
                                  "(50%: midpoint; 100%: full lines)")
        points = (region_points(self.macros, selected, extent)
                  if self.show_region.get() or self.show_average.get() else [])
        hull = convex_hull(points) if self.show_region.get() else []
        self.polygon.set_visible(len(hull) >= 3)
        if len(hull) >= 3:
            self.polygon.set_xy(hull)
        boundaries = points if self.show_region.get() else []
        self.boundaries.set_offsets(np.asarray(boundaries).reshape(-1, 2))

        segments = list(zip(points[::2], points[1::2]))
        average = average_region(segments) if self.show_average.get() else []
        self.average_polygon.set_visible(len(average) >= 3)
        if len(average) >= 3:
            self.average_polygon.set_xy(average)
        outline = average + average[:1] if len(average) >= 3 else average
        self.average_outline.set_data([point[0] for point in outline],
                                      [point[1] for point in outline])
        self.average_outline.set_marker("o" if len(average) == 1 else "")

        if (self.show_region.get() or self.show_average.get()) and not selected:
            self.status.configure(text="Select at least one pairing.")
        elif self.show_region.get() and len(hull) < 3:
            self.status.configure(text="No enclosed area for the selected pairings.")
        else:
            self.status.configure(text="")
        self.canvas.draw_idle()


def main():
    csv_path = Path(__file__).resolve().parent.parent / "data" / "macronutrients.csv"
    macros = load_macronutrients(csv_path)
    try:
        app = BlendFigure(macros)
    except ValueError as exc:
        raise SystemExit(f"Cannot create blend plot: {exc}") from exc
    app.mainloop()


if __name__ == "__main__":
    main()
