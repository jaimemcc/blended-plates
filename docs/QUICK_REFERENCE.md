# Meal Size Variation Model: Quick Reference Card

## 🚀 Quick Start (60 seconds)

### Install & Run GUI
```bash
cd C:\Users\jmc010\Github\blended-plates
pixi run python -m analysis.meal_size_variation
```
**You'll see:** Ternary plot with 9 pairs shown at 200 and 600 kcal meals

### Run Analysis
```bash
pixi run python -m analysis.analyze_meal_variation
```
**You'll get:** Summary table, statistics, and CSV export

### Run Tests
```bash
pixi run python -m unittest tests.test_meal_size_variation -v
```
**Result:** 15 tests, all passing ✅

---

## 🎯 Core Concept in 30 Seconds

**Question:** How do macro preferences change between small (200 kcal) and large (600 kcal) meals?

**Answer:** 
- Small meals → higher protein preference
- Large meals → more carb preference  
- Effect is **stronger for extreme blends** (high alignment)
- Neutral blends (50/50) show **no effect** (zero alignment)

**Formula:**
```
adjusted_fraction = base_fraction + meal_shift
where: meal_shift = -0.06 for small meal, +0.06 for large meal (scales with alignment)
```

---

## 📊 The 9 Pairs (Base Fractions)

| Carb | Protein | Fraction | Type | Expected Shift |
|------|---------|----------|------|----------------|
| fries | chicken | 0.30 | Protein-heavy | 0.12 (large) |
| fries | meatballs | 0.50 | Balanced | 0.00 (none) |
| fries | fishfingers | 0.60 | Carb-leaning | 0.06 (medium) |
| fusilli | chicken | 0.40 | Protein-leaning | 0.06 (medium) |
| fusilli | meatballs | 0.50 | Balanced | 0.00 (none) |
| fusilli | fishfingers | 0.70 | Carb-heavy | 0.12 (large) |
| potatoes | chicken | 0.45 | Mostly balanced | 0.03 (tiny) |
| potatoes | meatballs | 0.50 | Balanced | 0.00 (none) |
| potatoes | fishfingers | 0.65 | Carb-leaning | 0.09 (medium) |

---

## 🎮 GUI Controls Explained

| Control | Does | How to Use |
|---------|------|-----------|
| Adjustment Strength Slider | Scales effect magnitude | Drag left (0.5x) to right (2.0x) |
| Pair Checkboxes | Show/hide pairs | ✓ = visible, ✗ = hidden |
| "Show shift arrows" | Toggle arrow visibility | ✓ = show, ✗ = hide |
| Plot | Ternary space visualization | • Blue = 200 kcal<br>• Orange = 600 kcal<br>→ = shift direction/magnitude |

---

## 📈 Expected Results

### Overall Pattern
- **Small meals (200 kcal):** 35.8% average protein
- **Large meals (600 kcal):** 33.6% average protein
- **Difference:** -2.3 percentage points

### By Pair Type

**Extreme blends** (alignment ≥ 0.4):
- Shift: 0.09 - 0.12
- Effect: Noticeable

**Medium blends** (alignment ≈ 0.2):
- Shift: 0.06 - 0.09
- Effect: Subtle

**Balanced blends** (alignment = 0.0):
- Shift: 0.0
- Effect: None

---

## 🔧 Customization (3 Easy Changes)

### 1. Change a Base Fraction
**File:** `analysis/analyze_meal_variation.py` (line ~31)
```python
pair_map = {
    ("fries", "chicken"): 0.25,  # was 0.3 (more protein-focused)
    # ...
}
```

### 2. Increase/Decrease Effect Magnitude
**File:** `analysis/analyze_meal_variation.py` (line ~65)
```python
max_adjustment = 0.20  # was 0.15 (stronger effect)
```

### 3. Try Different Meal Sizes
**File:** `analysis/analyze_meal_variation.py` (line ~15)
```python
SMALL_MEAL = 150  # was 200
LARGE_MEAL = 750  # was 600
```

---

## 📁 File Guide

| File | Purpose | When to Use |
|------|---------|-------------|
| `meal_size_variation.py` | Interactive GUI | Explore visually, adjust sliders |
| `analyze_meal_variation.py` | Batch analysis | Generate reports, export data |
| `test_meal_size_variation.py` | Unit tests | Verify model correctness |
| `MEAL_SIZE_VARIATION_README.md` | General guide | First read for context |
| `MEAL_SIZE_VARIATION_GUIDE.md` | Deep dive | Understand mechanics |
| `MEAL_SIZE_VARIATION_EXAMPLES.md` | Walkthroughs | See concrete examples |
| `blend_analysis.csv` | Results | Analyze/plot in Excel |

---

## 🧮 Math Cheat Sheet

### Alignment (how "extreme" is the blend?)
```
alignment = |carb_fraction - 0.5| * 2

Examples:
  0.5 (50/50) → alignment = 0.0
  0.3 (30/70) → alignment = 0.4
  0.0 (pure protein) → alignment = 1.0
  0.7 (70/30) → alignment = 0.4
  1.0 (pure carbs) → alignment = 1.0
```

### Meal Normalization (time dimension)
```
meal_normalized = (meal_size - 200) / 400 * 2 - 1

Examples:
  200 kcal → -1
  400 kcal → 0
  600 kcal → +1
```

### Adjustment (the effect)
```
adjustment = max_adjustment * alignment * strength
           = 0.15 * alignment * strength

Examples (strength = 1.0):
  alignment 0.0 → adjustment 0.00
  alignment 0.4 → adjustment 0.06
  alignment 1.0 → adjustment 0.15
```

### Final Formula
```
result = base + meal_normalized * adjustment

For fries+chicken (base=0.3, alignment=0.4):
  Small (200): result = 0.3 + (-1) * 0.06 = 0.24
  Large (600): result = 0.3 + (1) * 0.06 = 0.36
```

---

## ✅ Verification Checklist

Before using in experiment, verify:

- [ ] GUI launches: `pixi run python -m analysis.meal_size_variation`
- [ ] Analysis runs: `pixi run python -m analysis.analyze_meal_variation`
- [ ] Tests pass: `pixi run python -m unittest tests.test_meal_size_variation`
- [ ] CSV file exists: `outputs/analysis/blend_analysis.csv`
- [ ] All 9 pairs appear in plot
- [ ] Small meal points show higher protein on average
- [ ] Neutral pairs (50/50) show zero shift
- [ ] Extreme pairs show largest shifts

---

## 🎓 When to Use What

| Goal | Use This |
|------|----------|
| Understand the model | MEAL_SIZE_VARIATION_GUIDE.md |
| See it in action | GUI (meal_size_variation.py) |
| Get numbers for analysis | CSV export (analyze_meal_variation.py) |
| Verify correctness | Tests (test_meal_size_variation.py) |
| Walk through examples | MEAL_SIZE_VARIATION_EXAMPLES.md |
| Customize parameters | Edit scripts, re-run |
| Compare with real data | Import CSV to Excel/Python |

---

## 🔍 Troubleshooting

| Issue | Solution |
|-------|----------|
| GUI doesn't appear | Check tkinter installation with `pixi run python -c "import tkinter"` |
| Import errors | Ensure you're in the right directory: `cd blended-plates` |
| Analysis runs but shows warnings | These are expected (missing foods in some macros) |
| CSV not created | Check that you have permission to write to `outputs/analysis/` |
| Tests fail | Check you have the latest code, run again |

---

## 💡 Tips

1. **Experiment with strength slider** (0.5x to 2.0x) to explore "what if the effect were stronger/weaker?"

2. **Toggle pairs on/off** to see how different combinations affect the overall pattern

3. **Compare with real data**: Plot model predictions vs. actual choices to validate

4. **Customize base fractions** per-person if you're modeling individual preferences

5. **Try different meal sizes** (100, 150, 200...750, 800 kcal) to explore different regimes

6. **Export and plot in Excel** for publication-ready figures

---

## 🚀 Next Steps

1. Run the GUI and explore interactively
2. Generate analysis and examine results
3. Customize base fractions to match your hypothesis
4. Validate against real choice data
5. Integrate into your meal-choice experiment

---

**Last Updated:** December 10, 2026
**Status:** Ready to use ✅
