# Meal Size Variation Model: Summary and Usage

## Overview

This model demonstrates how macronutrient blends can vary systematically across meal sizes, with the magnitude of variation scaled by how "aligned" a blend is with the protein-carbohydrate axis.

## Key Concepts

### 1. **Base Fraction**
Each of the 9 carb/protein pairs has a **baseline carb fraction** (0-1) representing its natural/preferred blend:
- **0.3** (fries + chicken): Skews toward protein side
- **0.5** (neutral pairs): Balanced
- **0.7** (potatoes + fishfingers): Strong carb skew

### 2. **Protein Axis Alignment**
The "alignment" measures how close a blend is to the protein or carb extremes:
- **0.0**: Perfectly balanced (50/50 carb/protein)
- **0.4**: Fairly extreme (30% carbs or 70% carbs)
- **1.0**: Pure protein or pure carbs

Formula:
```
alignment = |carb_fraction - 0.5| * 2
```

### 3. **Meal Size Effect**
The model adjusts carb fractions based on meal size:
- **Small meals (200 kcal)**: Higher protein preference → lower carb fraction
- **Large meals (600 kcal)**: Higher carb preference → higher carb fraction

The magnitude of adjustment scales with the blend's alignment:
```
adjustment = max_adjustment * alignment * strength_factor
small_meal_fraction = base_fraction - adjustment
large_meal_fraction = base_fraction + adjustment
```

Where:
- `max_adjustment` = 0.15 (maximum shift in carb fraction)
- `alignment` = how close the blend is to an extreme (0-1)
- `strength_factor` = user-adjustable parameter (0-2x)

## Results

### Observed Patterns

1. **Pairs at neutral (0.5)** show **zero shift** because neutral blends have zero alignment:
   - fries + meatballs
   - fusilli + meatballs
   - potatoes + meatballs

2. **Protein-skewed pairs** (alignment 0.2-0.4) show **small shifts (0.03-0.06)**:
   - potatoes + chicken: 0.030 shift
   - fries + fishfingers: 0.060 shift

3. **Extreme carb-skewed pairs** (alignment 0.4) show **largest shifts (0.12)**:
   - fries + chicken: 0.120 shift
   - fusilli + fishfingers: 0.120 shift

### Protein Percentage Changes

- **Average at 200 kcal**: 33.6% protein
- **Average at 600 kcal**: 35.8% protein  
- **Difference**: -2.3 percentage points (larger meals slightly more carb-heavy on average)

## Usage

### Interactive Visualization

```bash
pixi run python -m analysis.meal_size_variation
```

This opens a GUI with:
- **Left panel**: Controls for adjustment strength and pair selection
- **Right panel**: Ternary plot showing both meal sizes
  - **Blue dots**: 200 kcal meals (high protein)
  - **Orange dots**: 600 kcal meals (high carb)
  - **Arrows**: Direction and magnitude of shift

Adjust the **"Adjustment Strength"** slider to scale the effect (0-2x).

### Data Analysis

```bash
pixi run python -m analysis.analyze_meal_variation
```

This generates:
- Console output with summary table and statistics
- CSV export: `outputs/analysis/blend_analysis.csv`

## Customization

### Modifying Base Fractions

Edit the `get_carb_fraction_base()` function in either script:

```python
pair_map = {
    ("fries", "chicken"): 0.3,       # your custom value
    ("fries", "meatballs"): 0.5,
    # ...
}
```

### Modifying Adjustment Magnitude

Change `max_adjustment` in `adjust_carb_fraction()`:
```python
max_adjustment = 0.15  # increase to 0.2 for stronger effect
```

### Modifying the Effect Formula

The current formula is linear. You could try:
- **Quadratic**: `alignment ** 2` for sharper scaling
- **Smooth**: `0.5 * (1 - cos(alignment * π))` for smooth saturation
- **Stepped**: Different adjustments for different ranges

Edit the `adjust_carb_fraction()` function to experiment.

## Interpretation

### What Does This Tell Us?

1. **Extreme blends are sensitive to meal size**: Pairs that are very carb-heavy or very protein-heavy shift the most based on meal size.

2. **Balanced blends are stable**: Pairs that are already 50/50 don't change regardless of meal size (they have no "direction" to shift).

3. **The effect is modest**: Even at maximum, shifts are only 0.03-0.12 on the carb-fraction scale (3-12 percentage points on absolute carb%).

### Design Implications

If you want to test this in a real meal-choice experiment, you might:
- **High alignment pairs** (protein- or carb-skewed): Expect to see noticeable shifts between small and large meals
- **Neutral pairs**: Use as a control/baseline (should show minimal shift)
- **Adjust strength factor**: 1.0x matches the base model; 0x means no effect

## Technical Notes

- Macronutrient data loaded from `data/macronutrients.csv`
- Coordinates converted to ternary plot space using energy percentages
- Results exported to CSV for further analysis
- The model assumes equal weighting across the 9 pairs (can be customized)
