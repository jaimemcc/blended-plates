"""Analyze and export meal size variation data for all 9 blends."""

import csv
import itertools
from pathlib import Path

from src.nutrition import (
    calculate_blend_macros,
    load_macronutrients,
    ternary_xy,
)


CARBS = ("fries", "fusilli", "potatoes")
PROTEINS = ("chicken", "meatballs", "fishfingers")
PAIRS = tuple(itertools.product(CARBS, PROTEINS))

SMALL_MEAL = 200  # kcal
LARGE_MEAL = 600  # kcal
KCAL_PER_GRAM = (4, 9, 4)


def get_carb_fraction_base(pair):
    """
    Return the baseline carb fraction (0-1) for a pair.
    
    This determines where each pair sits relative to the protein-carb axis.
    Different pairs naturally have different optimal blends due to their
    macronutrient profiles. We vary this to show how the meal-size effect
    scales with how "aligned" a pair is to the protein axis.
    """
    pair_map = {
        ("fries", "chicken"): 0.3,       # skews toward protein side
        ("fries", "meatballs"): 0.5,     # neutral
        ("fries", "fishfingers"): 0.6,   # skews toward carbs
        ("fusilli", "chicken"): 0.4,     # skews toward protein
        ("fusilli", "meatballs"): 0.5,   # neutral
        ("fusilli", "fishfingers"): 0.7, # strong carb skew
        ("potatoes", "chicken"): 0.45,   # slight protein skew
        ("potatoes", "meatballs"): 0.5,  # neutral
        ("potatoes", "fishfingers"): 0.65, # carb skew
    }
    return pair_map.get(pair, 0.5)



def get_protein_axis_alignment(carb_fraction):
    """
    Return how closely a carb_fraction aligns with the protein axis (0-1).
    
    - carb_fraction=0 (100% protein): alignment=1
    - carb_fraction=0.5 (50/50): alignment=0
    - carb_fraction=1 (100% carb): alignment=1
    """
    distance_from_midpoint = abs(carb_fraction - 0.5) * 2
    return distance_from_midpoint


def adjust_carb_fraction(base_fraction, meal_size, alignment_factor=1.0):
    """
    Adjust the carb fraction based on meal size.
    
    For small meals (200 kcal): higher protein (lower carb fraction)
    For large meals (600 kcal): lower protein (higher carb fraction)
    
    The adjustment magnitude scales with how close the blend is to the protein axis.
    """
    # Normalize meal size to [-1, 1] where small=-1, large=1
    meal_normalized = (meal_size - SMALL_MEAL) / (LARGE_MEAL - SMALL_MEAL) * 2 - 1
    
    max_adjustment = 0.15
    protein_alignment = get_protein_axis_alignment(base_fraction)
    effective_adjustment = max_adjustment * protein_alignment * alignment_factor
    
    # For small meals (meal_normalized < 0), we subtract to reduce carbs
    # For large meals (meal_normalized > 0), we add to increase carbs
    adjusted = base_fraction + meal_normalized * effective_adjustment
    
    return max(0.0, min(1.0, adjusted))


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


def analyze_all_blends(macros, alignment_factor=1.0):
    """
    Generate analysis data for all 9 blends at both meal sizes.
    
    Returns list of dicts with columns:
      - pair: (carb_food, protein_food)
      - meal_size: 200 or 600
      - carb_fraction: the carb fraction used
      - carb_pct: resulting carb energy %
      - fat_pct: resulting fat energy %
      - protein_pct: resulting protein energy %
      - x, y: ternary coordinates
      - protein_alignment: how aligned with protein axis
      - shift_magnitude: |small_frac - large_frac|
    """
    results = []

    for pair in PAIRS:
        # Get base fraction for this pair
        base_fraction = get_carb_fraction_base(pair)
        # Analyze protein axis alignment for this pair
        alignment = get_protein_axis_alignment(base_fraction)

        for meal_size in [SMALL_MEAL, LARGE_MEAL]:
            adjusted_frac = adjust_carb_fraction(base_fraction, meal_size, alignment_factor)

            try:
                x, y = blend_point(macros, pair, adjusted_frac)
                carb_pct, fat_pct, protein_pct = calculate_blend_macros(
                    pair[0], 100 * adjusted_frac,
                    pair[1], 100 * (1 - adjusted_frac),
                    macros
                )

                results.append({
                    'pair': f"{pair[0]}+{pair[1]}",
                    'meal_size': meal_size,
                    'carb_fraction': adjusted_frac,
                    'carb_pct': carb_pct,
                    'fat_pct': fat_pct,
                    'protein_pct': protein_pct,
                    'x': x,
                    'y': y,
                    'protein_alignment': alignment,
                })

            except ValueError as e:
                print(f"Warning: Could not analyze {pair} at {meal_size} kcal: {e}")

    # Add shift magnitude for each pair
    for pair in PAIRS:
        small = next((r for r in results if r['pair'] == f"{pair[0]}+{pair[1]}" and r['meal_size'] == SMALL_MEAL), None)
        large = next((r for r in results if r['pair'] == f"{pair[0]}+{pair[1]}" and r['meal_size'] == LARGE_MEAL), None)

        if small and large:
            shift = abs(large['carb_fraction'] - small['carb_fraction'])
            small['shift_magnitude'] = shift
            large['shift_magnitude'] = shift

    return results


def print_summary(results):
    """Print a summary table of the results."""
    print("\n" + "=" * 100)
    print("MEAL SIZE VARIATION ANALYSIS")
    print("=" * 100)

    # Group by pair
    by_pair = {}
    for row in results:
        pair = row['pair']
        if pair not in by_pair:
            by_pair[pair] = {}
        by_pair[pair][row['meal_size']] = row

    print(f"\n{'Pair':<20} {'Meal':<6} {'Carb%':<8} {'Protein%':<10} {'Frac':<6} {'Shift':<6} {'Alignment':<10}")
    print("-" * 100)

    for pair in sorted(by_pair.keys()):
        sizes_dict = by_pair[pair]
        for meal_size in [SMALL_MEAL, LARGE_MEAL]:
            if meal_size in sizes_dict:
                r = sizes_dict[meal_size]
                shift = r.get('shift_magnitude', 0)
                alignment = r.get('protein_alignment', 0)
                print(
                    f"{pair:<20} {meal_size:<6} {r['carb_pct']:>7.1f}% {r['protein_pct']:>9.1f}% "
                    f"{r['carb_fraction']:>6.3f} {shift:>6.3f} {alignment:>10.2f}"
                )

    # Summary statistics
    print("\n" + "=" * 100)
    print("SUMMARY STATISTICS")
    print("=" * 100)

    small_results = [r for r in results if r['meal_size'] == SMALL_MEAL]
    large_results = [r for r in results if r['meal_size'] == LARGE_MEAL]

    avg_small_protein = sum(r['protein_pct'] for r in small_results) / len(small_results)
    avg_large_protein = sum(r['protein_pct'] for r in large_results) / len(large_results)

    print(f"Average protein % (200 kcal): {avg_small_protein:.1f}%")
    print(f"Average protein % (600 kcal): {avg_large_protein:.1f}%")
    print(f"Difference: {avg_small_protein - avg_large_protein:.1f} percentage points")

    max_shift = max(r.get('shift_magnitude', 0) for r in results)
    min_shift_values = [r.get('shift_magnitude', 0) for r in results if r.get('shift_magnitude', 0) > 0]
    min_shift = min(min_shift_values) if min_shift_values else 0
    print(f"\nMax carb-fraction shift: {max_shift:.3f}")
    print(f"Min carb-fraction shift: {min_shift:.3f}")


def export_csv(results, output_path):
    """Export results to CSV."""
    if not results:
        print("No results to export")
        return

    with open(output_path, 'w', newline='') as f:
        fieldnames = results[0].keys()
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(results)

    print(f"\nResults exported to {output_path}")


def main():
    csv_path = Path(__file__).resolve().parent.parent / "data" / "macronutrients.csv"
    macros = load_macronutrients(csv_path)

    if not macros:
        raise SystemExit("Cannot load macronutrients.csv")

    print("Analyzing meal size effects on blend choices...")
    results = analyze_all_blends(macros, alignment_factor=1.0)

    print_summary(results)

    # Export to CSV
    output_path = Path(__file__).resolve().parent.parent / "outputs" / "analysis" / "blend_analysis.csv"
    output_path.parent.mkdir(parents=True, exist_ok=True)
    export_csv(results, output_path)


if __name__ == "__main__":
    main()
