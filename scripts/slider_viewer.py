"""Simple slider viewer for checking generated meal images.

Usage (from the project root):
    pixi run python scripts/slider_viewer.py <root_folder>

The root folder holds one subfolder per carb/protein set, each containing
meal images named like meal0400_c175_p225.jpg (from compose_pilot.py), e.g.
    out/pilot/          (fries x meatballs)
    out/pilot_fusilli/  (fusilli x meatballs)
If the root folder itself contains meal images, it is shown as a single set.

Pick a set and a meal total from the drop-downs, then drag the slider (or use
the left/right arrow keys) to move from all-protein to all-carb for that total.
Displays macronutrient composition in ternary space on the right side.
Throwaway tool for checking images, not the experiment platform.
"""

import csv
import glob
import math
import os
import re
import sys
import tkinter as tk
from tkinter import ttk

from PIL import Image, ImageTk
import matplotlib.pyplot as plt
import matplotlib.backends.backend_tkagg as backend_tkagg
import numpy as np

PATTERN = re.compile(r"meal(\d{4})_c(\d{3})_p(\d{3})\.jpg$", re.IGNORECASE)
MAX_W, MAX_H = 1200, 800
DEFAULT_FOODS = {
    "pilot": ("fries", "meatballs"),
    "pilot_fusilli": ("fusilli", "meatballs"),
}
MACRO_KEYS = ("carbs_per_gram", "fat_per_gram", "protein_per_gram")
KCAL_PER_GRAM = (4, 9, 4)


def load_macronutrients(csv_path):
    """Load macronutrient data from CSV. Returns dict: food -> {carbs, fat, protein} per gram."""
    macros = {}
    try:
        with open(csv_path) as f:
            reader = csv.DictReader(f)
            for row in reader:
                if row.get('food'):
                    macros[row['food']] = {
                        'carbs_per_gram': float(row['carbs_per_gram']),
                        'fat_per_gram': float(row['fat_per_gram']),
                        'protein_per_gram': float(row['protein_per_gram']),
                    }
    except FileNotFoundError:
        print(f"Warning: {csv_path} not found. Ternary plot will not be available.")
    return macros


def calculate_blend_macros(carb_food, carb_kcal, protein_food, protein_kcal, macros):
    """Return carb, fat, protein percentages by macro mass, using 4/9/4 kcal/g."""
    amounts = [0.0, 0.0, 0.0]
    for food, kcal in ((carb_food, carb_kcal), (protein_food, protein_kcal)):
        if food not in macros:
            raise ValueError(f"Select a food with macronutrient data: {food or '(none)'}")
        values = [macros[food][key] for key in MACRO_KEYS]
        if any(not math.isfinite(value) or value < 0 for value in values) or sum(values) > 1:
            raise ValueError(f"Invalid per-gram macronutrient values for {food}")
        if not math.isfinite(kcal) or kcal < 0:
            raise ValueError(f"Invalid calories for {food}")
        energy_per_gram = sum(value * factor for value, factor in zip(values, KCAL_PER_GRAM))
        if energy_per_gram <= 0:
            raise ValueError(f"No macronutrient energy for {food}")
        food_grams = kcal / energy_per_gram
        for i, value in enumerate(values):
            amounts[i] += food_grams * value

    total = sum(amounts)
    if total <= 0:
        raise ValueError("The blend has no macronutrients to plot")
    return tuple(100 * amount / total for amount in amounts)


def ternary_xy(carb_pct, fat_pct, protein_pct):
    """Map normalized macronutrient percentages to Cartesian coordinates."""
    return fat_pct + 0.5 * protein_pct, protein_pct * math.sqrt(3) / 2


def ternary_percentages(x, y):
    """Return carb, fat and protein percentages from ternary coordinates."""
    protein = y / (math.sqrt(3) / 2)
    fat = x - protein / 2
    return 100 - fat - protein, fat, protein


def draw_ternary_axes(ax):
    """Draw the macronutrient triangle and its grid."""
    vertices = np.array([[0, 0], [100, 0], [50, 50 * np.sqrt(3)]])
    triangle = np.vstack([vertices, vertices[0]])
    ax.plot(triangle[:, 0], triangle[:, 1], "k-", linewidth=2)
    for t in (0.2, 0.4, 0.6, 0.8):
        for i in range(3):
            start = t * vertices[i] + (1 - t) * vertices[(i + 1) % 3]
            end = t * vertices[i] + (1 - t) * vertices[(i + 2) % 3]
            ax.plot([start[0], end[0]], [start[1], end[1]],
                    color="gray", alpha=0.3, linewidth=0.5)
    ax.text(0, -4, "100% carbs", fontsize=9, ha="left", va="top", fontweight="bold")
    ax.text(100, -4, "100% fat", fontsize=9, ha="right", va="top", fontweight="bold")
    ax.text(50, 88, "100% protein", fontsize=9, ha="center", va="bottom",
            fontweight="bold")
    ax.set_xlim(-15, 115)
    ax.set_ylim(-12, 102)
    ax.set_aspect("equal")
    ax.axis("off")


def index_meals(folder):
    """Return {total: {carb_kcal: (protein_kcal, path)}} for one folder."""
    meals = {}
    for path in glob.glob(os.path.join(folder, "*.jpg")):
        m = PATTERN.search(os.path.basename(path))
        if not m:
            continue
        total, c, p = int(m.group(1)), int(m.group(2)), int(m.group(3))
        meals.setdefault(total, {})[c] = (p, path)
    return meals


def index_sets(root):
    """Return {set_name: {total: {carb_kcal: (protein_kcal, path)}}} for every set under root."""
    sets = {}
    if index_meals(root):
        sets[os.path.basename(os.path.abspath(root))] = index_meals(root)
    for sub in sorted(os.listdir(root)):
        path = os.path.join(root, sub)
        if os.path.isdir(path):
            meals = index_meals(path)
            if meals:
                sets[sub] = meals
    return sets


class Viewer(tk.Tk):
    def __init__(self, root):
        super().__init__()
        self.title("Blended plates viewer")
        self.sets = index_sets(root)
        if not self.sets:
            raise SystemExit(f"No meal images (meal####_c###_p###.jpg) found in {root}")
        
        # Load macronutrient data
        script_dir = os.path.dirname(os.path.abspath(__file__))
        project_root = os.path.dirname(script_dir)
        macro_csv = os.path.join(project_root, 'macronutrients.csv')
        self.macros = load_macronutrients(macro_csv)
        
        self.photo = None
        self.cache = {}
        self.current_path = None
        self.image_render_key = None
        self.ternary_fig = None
        self.ternary_ax = None
        self.ternary_canvas = None
        self.ternary_scatter = None
        self.food_selections = {}

        # Reserve the slider before giving the remaining space to the image.
        bottom = ttk.Frame(self, padding=8)
        bottom.pack(side="bottom", fill="x")

        top = ttk.Frame(self, padding=8)
        top.pack(side="top", fill="x")
        ttk.Label(top, text="Set:").pack(side="left")
        self.set_var = tk.StringVar(value=sorted(self.sets)[0])
        set_combo = ttk.Combobox(top, textvariable=self.set_var, state="readonly", width=18,
                                 values=sorted(self.sets))
        set_combo.pack(side="left", padx=6)
        set_combo.bind("<<ComboboxSelected>>", lambda e: self.on_set_change())

        ttk.Label(top, text="Meal total (kcal):").pack(side="left", padx=(12, 0))
        self.total_var = tk.StringVar()
        self.total_combo = ttk.Combobox(top, textvariable=self.total_var, state="readonly", width=8)
        self.total_combo.pack(side="left", padx=6)
        self.total_combo.bind("<<ComboboxSelected>>", lambda e: self.on_total_change())

        self.info = ttk.Label(top, text="")
        self.info.pack(side="right")

        # Content frame: image on left, ternary plot on right
        content = ttk.Frame(self)
        content.pack(side="top", fill="both", expand=True, padx=8, pady=4)

        right = ttk.Frame(content, width=360)
        right.pack(side="right", fill="y", expand=False, padx=(8, 0))
        right.pack_propagate(False)
        self.ternary_frame = right
        ttk.Label(right, text="Foods used for macro plot:").pack(anchor="w")
        self.carb_food_var = tk.StringVar()
        self.protein_food_var = tk.StringVar()
        for label, variable in (("Carb side:", self.carb_food_var),
                                ("Protein side:", self.protein_food_var)):
            row = ttk.Frame(right)
            row.pack(fill="x")
            ttk.Label(row, text=label, width=13).pack(side="left")
            combo = ttk.Combobox(row, textvariable=variable, state="readonly",
                                 values=sorted(self.macros), width=18)
            combo.pack(side="left")
            combo.bind("<<ComboboxSelected>>", self.on_food_change)
        self.macro_status = ttk.Label(right, text="", wraplength=360)
        self.macro_status.pack(anchor="w")

        self.image_frame = ttk.Frame(content, width=900, height=560)
        self.image_frame.pack(side="left", fill="both", expand=True)
        self.image_frame.pack_propagate(False)
        self.image_label = ttk.Label(self.image_frame)
        self.image_label.pack(fill="both", expand=True)
        self.image_label.bind("<Configure>", self.on_image_resize)

        self.slider = ttk.Scale(bottom, from_=0, to=1, orient="horizontal", command=self.on_slide)
        self.slider.pack(fill="x", expand=True)
        labels = ttk.Frame(bottom)
        labels.pack(fill="x")
        ttk.Label(labels, text="all protein").pack(side="left")
        ttk.Label(labels, text="all carb").pack(side="right")

        width = min(MAX_W + 400, max(1, self.winfo_screenwidth() - 40))
        height = min(MAX_H + 120, max(1, self.winfo_screenheight() - 100))
        self.geometry(f"{width}x{height}")
        self.on_set_change()
        self.bind("<Left>", lambda e: self.step(-1))
        self.bind("<Right>", lambda e: self.step(1))

    @property
    def meals(self):
        return self.sets[self.set_var.get()]

    def on_set_change(self):
        foods = self.food_selections.get(self.set_var.get(),
                                         DEFAULT_FOODS.get(self.set_var.get(), ("", "")))
        self.carb_food_var.set(foods[0])
        self.protein_food_var.set(foods[1])
        totals = sorted(self.meals)
        self.total_combo.configure(values=[str(t) for t in totals])
        # Keep the current total if this set has it, otherwise use the first total.
        if int(self.total_var.get() or -1) not in totals:
            self.total_var.set(str(totals[0]))
        self.on_total_change()

    def on_food_change(self, event):
        self.food_selections[self.set_var.get()] = (
            self.carb_food_var.get(), self.protein_food_var.get()
        )
        self.show_index(int(round(float(self.slider.get()))))

    def on_total_change(self):
        self.steps = sorted(self.meals[int(self.total_var.get())].keys())  # carb kcal values
        self.slider.configure(from_=0, to=len(self.steps) - 1)
        self.slider.set(len(self.steps) // 2)
        self.show_index(len(self.steps) // 2)

    def on_slide(self, value):
        self.show_index(int(round(float(value))))

    def step(self, delta):
        idx = int(round(float(self.slider.get()))) + delta
        idx = max(0, min(len(self.steps) - 1, idx))
        self.slider.set(idx)
        self.show_index(idx)

    def show_index(self, idx):
        total = int(self.total_var.get())
        carb = self.steps[idx]
        protein, path = self.meals[total][carb]
        self.info.configure(text=f"carb {carb} kcal  |  protein {protein} kcal  |  total {total} kcal")
        
        if path not in self.cache:
            with Image.open(path) as img:
                img.thumbnail((MAX_W, MAX_H))
                self.cache[path] = img.copy()
        self.current_path = path
        self.render_image()
        
        # Update ternary plot
        self.update_ternary_plot(carb, protein)

    def on_image_resize(self, event):
        self.render_image()

    def render_image(self):
        if self.current_path is None:
            return
        width, height = self.image_label.winfo_width(), self.image_label.winfo_height()
        if width <= 1 or height <= 1:
            return
        key = (self.current_path, width, height)
        if key == self.image_render_key:
            return
        img = self.cache[self.current_path].copy()
        img.thumbnail((width, height), Image.Resampling.LANCZOS)
        self.photo = ImageTk.PhotoImage(img)
        self.image_label.configure(image=self.photo)
        self.image_render_key = key

    def update_ternary_plot(self, carb_kcal, protein_kcal):
        """Update the ternary plot with current blend composition."""
        try:
            if not self.macros:
                raise ValueError("No macronutrient data in macronutrients.csv")
            blend = calculate_blend_macros(
                self.carb_food_var.get(), carb_kcal,
                self.protein_food_var.get(), protein_kcal, self.macros
            )
        except ValueError as exc:
            self.macro_status.configure(text=f"Plot unavailable: {exc}")
            if self.ternary_canvas:
                self.ternary_canvas.get_tk_widget().pack_forget()
            return
        self.macro_status.configure(text="Percent of total macro grams (estimated)")
        if self.ternary_canvas:
            self.ternary_canvas.get_tk_widget().pack(side="top", anchor="n", padx=5, pady=5)

        carb_pct, fat_pct, protein_pct = blend
        
        # Create plot only once
        if self.ternary_fig is None:
            self._create_ternary_figure()
        
        # Update the scatter point
        x, y = ternary_xy(carb_pct, fat_pct, protein_pct)
        
        # Remove old scatter if it exists
        if self.ternary_scatter is not None:
            self.ternary_scatter.remove()
        
        # Add new scatter point
        self.ternary_scatter = self.ternary_ax.scatter([x], [y], c='red', s=300, marker='o', 
                                                       zorder=5, edgecolors='darkred', linewidth=2)
        
        # Update label
        label_text = f'C: {carb_pct:.1f}%\nF: {fat_pct:.1f}%\nP: {protein_pct:.1f}%'
        
        # Remove old text labels
        for txt in self.ternary_ax.texts:
            if 'C:' in txt.get_text():
                txt.remove()
        
        # Add new label
        self.ternary_ax.text(x + 3, y + 3, label_text, fontsize=8,
                           bbox=dict(boxstyle='round,pad=0.5', facecolor='lightyellow', 
                                   edgecolor='gray', linewidth=1))
        
        self.ternary_canvas.draw()

    def _create_ternary_figure(self):
        """Create the ternary plot figure once and reuse it."""
        dpi = 100
        fig_size = 3.2
        self.ternary_fig, self.ternary_ax = plt.subplots(figsize=(fig_size, fig_size), dpi=dpi)
        self.ternary_fig.patch.set_facecolor('white')
        self.ternary_fig.subplots_adjust(left=0.05, right=0.95, top=0.95, bottom=0.05)
        
        draw_ternary_axes(self.ternary_ax)
        
        # Embed in tkinter
        self.ternary_canvas = backend_tkagg.FigureCanvasTkAgg(self.ternary_fig, master=self.ternary_frame)
        self.ternary_canvas.draw()
        canvas_widget = self.ternary_canvas.get_tk_widget()
        canvas_widget.pack(side="top", anchor="n", padx=5, pady=5)

if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    Viewer(sys.argv[1]).mainloop()
