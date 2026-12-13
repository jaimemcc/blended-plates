"""Macronutrient calculations and ternary coordinates."""

import csv
import math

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
