"""Interactive ternary visualization for exploring meal size effects on blends.

Drag the blue and orange dots along each line to explore
how blend composition varies with meal size.
"""

import itertools
from pathlib import Path
import tkinter as tk
from tkinter import ttk

from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure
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

SMALL_MEAL = 200  # kcal
LARGE_MEAL = 600  # kcal

SMALL_COLOR = "#1f77b4"  # Blue
LARGE_COLOR = "#ff7f0e"  # Orange


class BlendLineVisualization(tk.Tk):
    def __init__(self, macros):
        super().__init__()
        self.macros = macros
        self.title("Meal Size Blend Exploration")
        self.geometry("1200x800")

        main_frame = ttk.Frame(self)
        main_frame.pack(fill="both", expand=True, padx=10, pady=10)

        # Left panel: controls
        control_frame = ttk.LabelFrame(main_frame, text="Controls", padding=10)
        control_frame.pack(side="left", fill="y", padx=(0, 10), anchor="n")

        # Legend
        legend_frame = ttk.LabelFrame(control_frame, text="Legend", padding=8)
        legend_frame.pack(anchor="w", fill="x", pady=(0, 10))
        
        ttk.Label(legend_frame, text="Dot colors:", font=("Arial", 9, "bold")).pack(anchor="w")
        
        small_row = ttk.Frame(legend_frame)
        small_row.pack(anchor="w", fill="x", pady=2)
        tk.Frame(small_row, background=SMALL_COLOR, width=16, height=16).pack(side="left", padx=(0, 6))
        ttk.Label(small_row, text="Solid: 200 kcal (small)", font=("Arial", 9)).pack(side="left")
        
        large_row = ttk.Frame(legend_frame)
        large_row.pack(anchor="w", fill="x", pady=2)
        tk.Frame(large_row, background=LARGE_COLOR, width=16, height=16).pack(side="left", padx=(0, 6))
        ttk.Label(large_row, text="Solid: 600 kcal (large)", font=("Arial", 9)).pack(side="left")

        # Visibility checkboxes
        ttk.Label(control_frame, text="Show Lines:", font=("Arial", 9, "bold")).pack(anchor="w", pady=(10, 5))
        
        self.pair_vars = {}
        checkbox_frame = ttk.Frame(control_frame)
        checkbox_frame.pack(anchor="w", fill="x")
        
        for pair, color in zip(PAIRS, COLORS):
            var = tk.BooleanVar(value=True)
            self.pair_vars[pair] = var
            row = ttk.Frame(checkbox_frame)
            row.pack(anchor="w", fill="x", pady=1)
            tk.Frame(row, background=color, width=10, height=10).pack(side="left", padx=(0, 4))
            ttk.Checkbutton(
                row, text=f"{pair[0]} + {pair[1]}", variable=var,
                command=self.update_visibility
            ).pack(side="left")

        ttk.Separator(control_frame, orient="horizontal").pack(fill="x", pady=10)

        self.info_text = ttk.Label(
            control_frame,
            text=(
                "Drag dots along colored\n"
                "lines to explore blend\n"
                "compositions.\n\n"
                "Each line represents\n"
                "one food pair.\n\n"
                "━━━━━━━━━━━━━━━━━━━━━\n\n"
                "Current selections:"
            ),
            wraplength=180,
            justify="left",
            background="#f0f0f0",
            padding=10,
            font=("Arial", 9)
        )
        self.info_text.pack(anchor="w", fill="both", expand=False, pady=(10, 0))

        self.selection_text = ttk.Label(
            control_frame,
            text="(none)",
            wraplength=180,
            justify="left",
            font=("Arial", 8, "italic")
        )
        self.selection_text.pack(anchor="w", fill="both", expand=True, pady=(5, 0))

        # Right panel: ternary plot
        plot_frame = ttk.LabelFrame(main_frame, text="Ternary Plot", padding=10)
        plot_frame.pack(side="right", fill="both", expand=True)

        self.figure = Figure(figsize=(8, 8), dpi=100)
        self.figure.subplots_adjust(left=0.1, right=0.9, bottom=0.1, top=0.95)
        self.ax = self.figure.add_subplot(111)
        draw_ternary_axes(self.ax)

        self.canvas = FigureCanvasTkAgg(self.figure, master=plot_frame)
        self.canvas.get_tk_widget().pack(fill="both", expand=True)

        # Data structures for blends
        self.blend_lines = {}  # pair -> [(x1, y1), (x2, y2)]
        self.small_dots = {}   # pair -> scatter artist
        self.large_dots = {}   # pair -> scatter artist
        self.line_artists = {} # pair -> line artist
        self.avg_vector_arrow = None  # Average vector overlay
        
        # State for dragging
        self.dragging = None   # (pair, 'small' or 'large', press event)
        self.selected_pair = None
        
        # Store positions along each blend line (0-1, where 0 is one end, 1 is other)
        self.positions = {}  # pair -> (small_t, large_t)
        
        # Connect mouse events
        self.canvas.mpl_connect('button_press_event', self.on_press)
        self.canvas.mpl_connect('button_release_event', self.on_release)
        self.canvas.mpl_connect('motion_notify_event', self.on_motion)
        
        self.draw_blends()

    def draw_blends(self):
        """Draw lines for each blend, with draggable dots at 200 and 600 kcal."""
        
        for pair, color in zip(PAIRS, COLORS):
            carb_food, protein_food = pair
            
            # Calculate ternary point for 100% carb food, 0% protein food
            try:
                carb_macros = calculate_blend_macros(carb_food, 100, protein_food, 0, self.macros)
                carb_energy = [mass * factor for mass, factor in zip(carb_macros, KCAL_PER_GRAM)]
                carb_energy_pct = tuple(100 * value / sum(carb_energy) for value in carb_energy)
                pt1 = ternary_xy(*carb_energy_pct)
                
                # Calculate ternary point for 0% carb food, 100% protein food
                protein_macros = calculate_blend_macros(carb_food, 0, protein_food, 100, self.macros)
                protein_energy = [mass * factor for mass, factor in zip(protein_macros, KCAL_PER_GRAM)]
                protein_energy_pct = tuple(100 * value / sum(protein_energy) for value in protein_energy)
                pt2 = ternary_xy(*protein_energy_pct)
            except (ValueError, KeyError):
                # Skip this pair if we can't calculate macros
                continue
            
            self.blend_lines[pair] = (pt1, pt2)
            
            # Draw the line with the pair's unique color
            line, = self.ax.plot([pt1[0], pt2[0]], [pt1[1], pt2[1]], 
                                 color=color, alpha=0.4, linewidth=2, zorder=1)
            self.line_artists[pair] = line
            
            # Initialize positions: small meal at 0.3, large meal at 0.7
            if pair not in self.positions:
                self.positions[pair] = (0.3, 0.7)
            
            small_t, large_t = self.positions[pair]
            
            # Create scatter plots for the dots - both use the line's color but different alphas
            # Small meal: lower alpha (more transparent)
            small_pt = (pt1[0] + (pt2[0] - pt1[0]) * small_t, 
                       pt1[1] + (pt2[1] - pt1[1]) * small_t)
            self.small_dots[pair] = self.ax.scatter([small_pt[0]], [small_pt[1]], 
                                                     s=150, c=color, alpha=0.4,
                                                     edgecolors='black', linewidth=1.5, zorder=5)
            
            # Large meal: higher alpha (more saturated/opaque)
            large_pt = (pt1[0] + (pt2[0] - pt1[0]) * large_t, 
                       pt1[1] + (pt2[1] - pt1[1]) * large_t)
            self.large_dots[pair] = self.ax.scatter([large_pt[0]], [large_pt[1]], 
                                                     s=150, c=color, alpha=0.95,
                                                     edgecolors='black', linewidth=1.5, zorder=5)
        
        self.draw_average_vector()
        self.canvas.draw_idle()

    def update_visibility(self):
        """Update line visibility based on checkboxes."""
        for pair in PAIRS:
            if pair in self.line_artists:
                self.line_artists[pair].set_visible(self.pair_vars[pair].get())
                if pair in self.small_dots:
                    self.small_dots[pair].set_visible(self.pair_vars[pair].get())
                if pair in self.large_dots:
                    self.large_dots[pair].set_visible(self.pair_vars[pair].get())
        
        self.draw_average_vector()
        self.canvas.draw_idle()

    def project_to_line(self, point, line_pt1, line_pt2):
        """Project a point onto a line segment and return (t, projected_point).
        
        t=0 is line_pt1, t=1 is line_pt2.
        """
        px, py = point
        x1, y1 = line_pt1
        x2, y2 = line_pt2
        
        # Vector from pt1 to pt2
        dx = x2 - x1
        dy = y2 - y1
        length_sq = dx * dx + dy * dy
        
        if length_sq < 1e-10:
            return 0.5, line_pt1
        
        # Parameter t for projection
        t = ((px - x1) * dx + (py - y1) * dy) / length_sq
        t = max(0, min(1, t))  # Clamp to line segment
        
        proj_pt = (x1 + t * dx, y1 + t * dy)
        return t, proj_pt

    def on_press(self, event):
        """Handle mouse press - start dragging a dot."""
        if event.inaxes != self.ax or event.xdata is None:
            return
        
        point = (event.xdata, event.ydata)
        
        # Check which dot is closest
        min_dist = 2.0  # tolerance
        closest = None
        
        for pair in PAIRS:
            if not self.pair_vars[pair].get():
                continue
                
            small_t, large_t = self.positions[pair]
            line_pt1, line_pt2 = self.blend_lines[pair]
            
            # Small dot position
            small_pt = (line_pt1[0] + (line_pt2[0] - line_pt1[0]) * small_t,
                       line_pt1[1] + (line_pt2[1] - line_pt1[1]) * small_t)
            dist_small = np.sqrt((point[0] - small_pt[0])**2 + (point[1] - small_pt[1])**2)
            
            if dist_small < min_dist:
                min_dist = dist_small
                closest = (pair, 'small', event)
            
            # Large dot position
            large_pt = (line_pt1[0] + (line_pt2[0] - line_pt1[0]) * large_t,
                       line_pt1[1] + (line_pt2[1] - line_pt1[1]) * large_t)
            dist_large = np.sqrt((point[0] - large_pt[0])**2 + (point[1] - large_pt[1])**2)
            
            if dist_large < min_dist:
                min_dist = dist_large
                closest = (pair, 'large', event)
        
        if closest:
            self.dragging = closest
            self.selected_pair = closest[0]
            self.update_selection_text()

    def on_release(self, event):
        """Handle mouse release - stop dragging."""
        self.dragging = None

    def on_motion(self, event):
        """Handle mouse motion - drag dot along line."""
        if self.dragging is None or event.inaxes != self.ax or event.xdata is None:
            return
        
        pair, dot_type, _ = self.dragging
        point = (event.xdata, event.ydata)
        
        line_pt1, line_pt2 = self.blend_lines[pair]
        t, proj_pt = self.project_to_line(point, line_pt1, line_pt2)
        
        # Update position
        small_t, large_t = self.positions[pair]
        if dot_type == 'small':
            self.positions[pair] = (t, large_t)
        else:
            self.positions[pair] = (small_t, t)
        
        # Update scatter plot
        if dot_type == 'small':
            self.small_dots[pair].set_offsets([proj_pt])
        else:
            self.large_dots[pair].set_offsets([proj_pt])
        
        self.draw_average_vector()
        self.canvas.draw_idle()

    def draw_average_vector(self):
        """Draw the average vector from all visible dot pairs."""
        from matplotlib.patches import FancyArrowPatch
        
        # Remove old arrow if it exists
        if self.avg_vector_arrow is not None:
            self.avg_vector_arrow.remove()
            self.avg_vector_arrow = None
        
        # Collect all vectors from visible pairs
        vectors = []
        small_points = []
        
        for pair in PAIRS:
            if not self.pair_vars[pair].get() or pair not in self.blend_lines:
                continue
            
            small_t, large_t = self.positions[pair]
            line_pt1, line_pt2 = self.blend_lines[pair]
            
            # Calculate small and large dot positions
            small_pt = (line_pt1[0] + (line_pt2[0] - line_pt1[0]) * small_t,
                       line_pt1[1] + (line_pt2[1] - line_pt1[1]) * small_t)
            large_pt = (line_pt1[0] + (line_pt2[0] - line_pt1[0]) * large_t,
                       line_pt1[1] + (line_pt2[1] - line_pt1[1]) * large_t)
            
            small_points.append(small_pt)
            
            # Vector from small to large
            vector = (large_pt[0] - small_pt[0], large_pt[1] - small_pt[1])
            vectors.append(vector)
        
        if not vectors:
            return
        
        # Calculate average vector from individual pair vectors
        avg_vector = (
            np.mean([v[0] for v in vectors]),
            np.mean([v[1] for v in vectors])
        )
        
        # Calculate centroid of small meals as the starting point
        small_centroid = (
            np.mean([pt[0] for pt in small_points]),
            np.mean([pt[1] for pt in small_points])
        )
        
        # End point: start + average vector
        end_point = (
            small_centroid[0] + avg_vector[0],
            small_centroid[1] + avg_vector[1]
        )
        
        # Draw the average vector as a bold arrow
        self.avg_vector_arrow = FancyArrowPatch(
            small_centroid, end_point,
            arrowstyle="-|>", mutation_scale=25,
            color="darkred", alpha=0.7, linewidth=3,
            zorder=10, linestyle='--'
        )
        self.ax.add_patch(self.avg_vector_arrow)

    def update_selection_text(self):
        """Update the selection text display."""
        if self.selected_pair:
            carb, protein = self.selected_pair
            small_t, large_t = self.positions[self.selected_pair]
            text = f"{carb} + {protein}\n\n200kcal: {small_t:.1%}\n600kcal: {large_t:.1%}"
            self.selection_text.config(text=text)
        else:
            self.selection_text.config(text="(none)")


def main():
    csv_path = Path(__file__).resolve().parent.parent / "data" / "macronutrients.csv"
    macros = load_macronutrients(csv_path)
    if not macros:
        raise SystemExit("Cannot load macronutrients.csv")

    app = BlendLineVisualization(macros)
    app.mainloop()


if __name__ == "__main__":
    main()
