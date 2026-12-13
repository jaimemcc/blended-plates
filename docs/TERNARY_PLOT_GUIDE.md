# Ternary Plot Feature Guide

## Overview

The GUI now includes a **ternary plot** that visualizes the macronutrient composition (protein, carbs, fat) of your chosen blend in real-time as you adjust the slider.

## Changes Made

### 1. Macronutrient data: `data/macronutrients.csv`
Contains estimated macronutrient values per gram for each food:
- **fries**: 0.17g carbs, 0.15g fat, 0.03g protein
- **chicken**: 0.00g carbs, 0.07g fat, 0.31g protein
- **meatballs**: 0.03g carbs, 0.12g fat, 0.18g protein
- **fusilli**: 0.72g carbs, 0.02g fat, 0.13g protein
- **potatoes**: 0.17g carbs, 0.00g fat, 0.02g protein
- **fishfingers**: 0.15g carbs, 0.08g fat, 0.13g protein

**Note**: These are educated guesses. You can refine them with real nutritional data later by editing this CSV file.

### 2. Updated: `stimuli/slider_viewer.py`
Enhanced with:
- Macronutrient data loading from CSV
- Automatic ternary plot generation
- Real-time updates as you move the slider
- Side-by-side display: meal image on left, ternary plot on right

### 3. Updated: `pixi.toml`
Added matplotlib as a dependency for plotting.

## How to Use

```bash
pixi run gui
```

1. **Select a Set**: Choose an image set from the dropdown, then check or choose the foods on each side above the plot
2. **Select Meal Total**: Choose the total kcal for the meal
3. **Adjust Slider**: Drag the slider to blend between all-protein (left) and all-carb (right)
4. **Watch the Plot**: The ternary plot on the right updates in real-time, showing the macronutrient composition as a point on the triangle
   - **Bottom-left corner** = 100% carbs
   - **Bottom-right corner** = 100% fat
   - **Top corner** = 100% protein
   - **Red dot** = current blend composition

## Macronutrient Calculation

For each blend:
1. Estimate each food's energy density from its CSV values (4 kcal/g carbohydrate and protein, 9 kcal/g fat); divide that food's kcal by its estimated kcal per gram to get food weight
2. Calculate total macros in grams using per-gram values from CSV
3. Normalize to percentages
4. Plot on ternary triangle

## Refining the Data

The percentages are by macro mass, not by calories. The energy-density estimate
may differ from the actual food-label energy. The fusilli entry currently
describes dry pasta; use the values for the prepared food shown in the photos.
When you have access to real nutritional values:
1. Edit `data/macronutrients.csv` with the actual per-gram values
2. Restart the GUI
3. The plots will use the new data

## Technical Notes

- The ternary plot uses matplotlib's native drawing capabilities (no external ternary library)
- Check the food selectors above the plot: `pilot` defaults to fries and meatballs and `pilot_fusilli` to fusilli and meatballs. For other sets, select both foods manually. Selections last until the viewer closes.
- If a food is not selected or the values are invalid, the viewer shows a message instead of a plot
- The layout dynamically adjusts when you resize the window
