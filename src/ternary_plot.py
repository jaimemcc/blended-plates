"""Shared Matplotlib ternary axes."""

import numpy as np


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
