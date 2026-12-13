# Meal Size Variation Model: Implementation Summary

## What Was Built

A complete system for modeling and visualizing how macronutrient blend choices might vary systematically across meal sizes (200 kcal vs 600 kcal), with the effect scaled based on how "aligned" each blend is with the protein-carbohydrate axis.

## Files Created

### Scripts (Python)
| File | Purpose | Size |
|------|---------|------|
| `analysis/meal_size_variation.py` | Interactive GUI visualization | 11 KB |
| `analysis/analyze_meal_variation.py` | Command-line analysis & CSV export | 9 KB |
| `tests/test_meal_size_variation.py` | Comprehensive unit tests (15 tests, all passing) | 7 KB |

### Documentation (Markdown)
| File | Purpose |
|------|---------|
| `MEAL_SIZE_VARIATION_README.md` | Quick start guide and customization instructions |
| `MEAL_SIZE_VARIATION_GUIDE.md` | Detailed model mechanics and design decisions |
| `MEAL_SIZE_VARIATION_EXAMPLES.md` | Walkthrough of concrete scenarios and calculations |
| This file | Implementation summary |

### Generated Data
| File | Purpose |
|------|---------|
| `outputs/analysis/blend_analysis.csv` | Exported analysis results (18 rows + header) |

## Key Features

### 1. Interactive Visualization
- **GUI with Tkinter + Matplotlib**
- Ternary plot showing all 9 pairs at both meal sizes
- Color-coded points (blue=200 kcal, orange=600 kcal)
- Arrows showing direction/magnitude of effect
- Real-time adjustment slider (0-2x strength)
- Pair selection checkboxes

### 2. Data Analysis
- Comprehensive summary statistics
- Per-pair breakdown of shifts
- CSV export for further analysis
- Summary of protein percentage changes

### 3. Full Test Coverage
- 15 unit tests covering:
  - Alignment calculation correctness
  - Meal size adjustment logic
  - Boundary conditions and clamping
  - Data consistency in ternary space

## Model Mechanics

### Core Formula

```
adjusted_fraction = base_fraction + meal_normalized * adjustment

where:
  meal_normalized = (meal_size - 200) / 400 * 2 - 1  → [-1, 1]
  adjustment = 0.15 * alignment * strength_factor
  alignment = |base_fraction - 0.5| * 2             → [0, 1]
```

### Result Pattern

| Scenario | Effect |
|----------|--------|
| Protein-skewed (0.3 base) | 0.12 shift (12 percentage points) |
| Neutral (0.5 base) | 0.00 shift (no effect) |
| Carb-skewed (0.7 base) | 0.12 shift (12 percentage points) |
| Nearly-balanced (0.45 base) | 0.03 shift (subtle effect) |

### Observed Results

From the analysis of all 9 pairs:

**Small Meals (200 kcal):**
- Average protein: **35.8%**
- Pairs range: 17.1% - 66.8%

**Large Meals (600 kcal):**
- Average protein: **33.6%**
- Pairs range: 19.2% - 58.9%

**Difference:** -2.3 percentage points (larger meals slightly more carb-heavy on average)

## Usage Examples

### View Interactive Plot
```bash
pixi run python -m analysis.meal_size_variation
```
Then interact with:
- Adjustment strength slider
- Pair checkboxes
- Arrow visibility toggle

### Generate Analysis
```bash
pixi run python -m analysis.analyze_meal_variation
```
Outputs:
- Summary table to console
- Statistics summary
- CSV export to `outputs/analysis/blend_analysis.csv`

### Run Tests
```bash
pixi run python -m unittest tests.test_meal_size_variation -v
```
Expected: 15 tests, 15 passed

## Customization Points

All customization happens in one place (function `adjust_carb_fraction()` or `get_carb_fraction_base()`):

### 1. Base Fractions
Edit `get_carb_fraction_base()` to personalize pair preferences:
```python
pair_map = {
    ("fries", "chicken"): 0.25,  # Make more protein-focused
    ("fusilli", "fishfingers"): 0.75,  # Make more carb-focused
    # ...
}
```

### 2. Maximum Effect
Change `max_adjustment = 0.15` to `0.20` for stronger effect or `0.10` for weaker

### 3. Scaling Function
Replace linear scaling (`alignment`) with:
- **Quadratic**: `alignment ** 2`
- **Smooth**: `0.5 * (1 - cos(alignment * π))`
- **Stepped**: `1.0 if alignment > 0.3 else 0.0`

### 4. Meal Sizes
Change `SMALL_MEAL = 200` or `LARGE_MEAL = 600` to explore different ranges

## Validation & Testing

### Unit Tests (15 total, all passing)
- ✅ Alignment at extremes = 1.0
- ✅ Alignment at midpoint = 0.0
- ✅ Symmetric alignment around 0.5
- ✅ Neutral blends show zero shift
- ✅ Small meals reduce carb fraction
- ✅ Large meals increase carb fraction
- ✅ Adjustment scales with alignment
- ✅ Zero strength produces no effect
- ✅ Results clamp to [0, 1]
- ✅ Ternary coordinates in valid range
- ✅ All 9 pairs have base fractions
- ✅ Base fractions vary across pairs
- ✅ Shift magnitude scales correctly

### Data Quality
- All ternary coordinates lie within the triangle
- Carb fractions stay within [0, 1]
- Protein/carb/fat percentages sum to 100%

## Integration with Existing Code

The model uses existing utilities from your project:
- `slider_viewer.load_macronutrients()` - Load CSV data
- `slider_viewer.calculate_blend_macros()` - Compute macro percentages
- `slider_viewer.ternary_xy()` - Convert to ternary coordinates
- `slider_viewer.draw_ternary_axes()` - Draw plot axes

**No changes** were made to existing files, only added new files.

## Next Steps

### For Validation
1. Collect real choice data (ask people: what macros do you prefer at 200 vs 600 kcal?)
2. Compare with model predictions
3. Adjust base fractions and `max_adjustment` to fit reality

### For Exploration
1. Try different meal sizes (100 kcal? 1000 kcal?)
2. Test nonlinear scaling functions
3. Add more factors (time of day, activity level, food type)
4. Create user profiles with personalized base fractions

### For Implementation
1. Export model predictions to your meal-choice experiment platform
2. Use as "baseline expectations" to compare against real choices
3. Build adaptive model that learns from user feedback

## File Locations

**All new files are in the repository root:**
- Scripts: `analysis/*.py`
- Tests: `tests/*.py`
- Docs: `MEAL_SIZE_VARIATION_*.md`
- Data: `outputs/analysis/blend_analysis.csv`

## Dependencies

Already in `pixi.toml`:
- `matplotlib` - for plotting
- `numpy` - for ternary calculations
- `tkinter` - built-in with Python

No new dependencies were added.

## Questions?

Refer to documentation files in order of detail:
1. **MEAL_SIZE_VARIATION_README.md** - Quick reference
2. **MEAL_SIZE_VARIATION_GUIDE.md** - Detailed mechanics
3. **MEAL_SIZE_VARIATION_EXAMPLES.md** - Concrete walkthroughs
4. **Code comments** - Implementation details

---

**Created:** December 10, 2026
**Status:** Complete and tested ✓
**Tests:** 15/15 passing ✓
**Documentation:** 3 guides + inline comments ✓
