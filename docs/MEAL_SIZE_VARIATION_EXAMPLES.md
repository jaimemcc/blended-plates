# Meal Size Variation: Example Scenarios

This document walks through concrete examples of how the model works and what results to expect.

## Scenario 1: Protein-Skewed Pair (fries + chicken)

**Base fraction: 0.3** (30% carbs, 70% protein preference)
**Alignment: 0.4** (fairly extreme, far from 50/50)

### How It Works

```
Step 1: Base fraction
  base = 0.3 (30% carbs)
  
Step 2: Calculate alignment
  alignment = |0.3 - 0.5| * 2 = 0.4
  
Step 3: Small meal (200 kcal)
  meal_normalized = (200 - 200) / 400 * 2 - 1 = -1
  adjustment = 0.15 * 0.4 * 1.0 = 0.06
  result = 0.3 + (-1) * 0.06 = 0.3 - 0.06 = 0.24
  → 24% carbs, 76% protein
  
Step 4: Large meal (600 kcal)
  meal_normalized = (600 - 200) / 400 * 2 - 1 = +1
  adjustment = 0.15 * 0.4 * 1.0 = 0.06
  result = 0.3 + (1) * 0.06 = 0.3 + 0.06 = 0.36
  → 36% carbs, 64% protein
```

### Result

- **Small meal**: 76% protein (very high)
- **Large meal**: 64% protein (still high, but more carbs)
- **Shift**: 0.12 on carb-fraction scale (12 percentage point shift)
- **Interpretation**: Strong protein preference, but willing to accept more carbs in larger meals

---

## Scenario 2: Neutral Pair (fries + meatballs)

**Base fraction: 0.5** (50/50 blend)
**Alignment: 0.0** (perfectly balanced)

### How It Works

```
Step 1: Base fraction
  base = 0.5 (50% carbs)
  
Step 2: Calculate alignment
  alignment = |0.5 - 0.5| * 2 = 0.0
  
Step 3: Small meal (200 kcal)
  meal_normalized = -1
  adjustment = 0.15 * 0.0 * 1.0 = 0.0  ← No effect!
  result = 0.5 + (-1) * 0.0 = 0.5
  → 50% carbs, 50% protein
  
Step 4: Large meal (600 kcal)
  meal_normalized = +1
  adjustment = 0.15 * 0.0 * 1.0 = 0.0  ← No effect!
  result = 0.5 + (1) * 0.0 = 0.5
  → 50% carbs, 50% protein
```

### Result

- **Small meal**: 50% protein
- **Large meal**: 50% protein
- **Shift**: 0.0 (no shift at all)
- **Interpretation**: This is a stable "default" blend unaffected by meal size

---

## Scenario 3: Carb-Skewed Pair (fusilli + fishfingers)

**Base fraction: 0.7** (70% carbs)
**Alignment: 0.4** (fairly extreme, far from 50/50)

### How It Works

```
Step 1: Base fraction
  base = 0.7 (70% carbs, 30% protein preference)
  
Step 2: Calculate alignment
  alignment = |0.7 - 0.5| * 2 = 0.4
  
Step 3: Small meal (200 kcal)
  meal_normalized = -1
  adjustment = 0.15 * 0.4 * 1.0 = 0.06
  result = 0.7 + (-1) * 0.06 = 0.7 - 0.06 = 0.64
  → 64% carbs, 36% protein
  
Step 4: Large meal (600 kcal)
  meal_normalized = +1
  adjustment = 0.15 * 0.4 * 1.0 = 0.06
  result = 0.7 + (1) * 0.06 = 0.7 + 0.06 = 0.76
  → 76% carbs, 24% protein
```

### Result

- **Small meal**: 64% carbs (less than base)
- **Large meal**: 76% carbs (more than base)
- **Shift**: 0.12 on carb-fraction scale
- **Interpretation**: Carb-preference pair, but prefers a bit more protein in smaller meals

---

## Scenario 4: Effect of Strength Parameter

What happens when you adjust the "Adjustment Strength" slider in the GUI?

### Base case: fries + chicken, strength = 1.0x

```
Small meal carb fraction: 0.24
Large meal carb fraction: 0.36
Shift: 0.12
```

### Low strength: 0.5x

```
adjustment = 0.15 * 0.4 * 0.5 = 0.03
small result = 0.3 - 0.03 = 0.27
large result = 0.3 + 0.03 = 0.33
Shift: 0.06  ← Half as large
```

### High strength: 2.0x

```
adjustment = 0.15 * 0.4 * 2.0 = 0.12
small result = 0.3 - 0.12 = 0.18
large result = 0.3 + 0.12 = 0.42
Shift: 0.24  ← Twice as large
```

**Interpretation**: The strength slider lets you explore "what if the effect were stronger/weaker?"

---

## Scenario 5: Slight Protein Skew (potatoes + chicken)

**Base fraction: 0.45** (45% carbs, slight protein preference)
**Alignment: 0.1** (slight skew, mostly balanced)

### How It Works

```
Step 1: Base fraction
  base = 0.45
  
Step 2: Calculate alignment
  alignment = |0.45 - 0.5| * 2 = 0.1  ← Small alignment value
  
Step 3: Small meal (200 kcal)
  adjustment = 0.15 * 0.1 * 1.0 = 0.015
  result = 0.45 - 0.015 = 0.435
  
Step 4: Large meal (600 kcal)
  adjustment = 0.15 * 0.1 * 1.0 = 0.015
  result = 0.45 + 0.015 = 0.465
```

### Result

- **Small meal**: 43.5% carbs
- **Large meal**: 46.5% carbs
- **Shift**: 0.03 on carb-fraction scale (small!)
- **Interpretation**: Subtle effect because the pair is already close to balanced

---

## Summary Table

| Scenario | Base | Alignment | Small Frac | Large Frac | Shift | Key Insight |
|----------|------|-----------|-----------|-----------|-------|-------------|
| Protein-skewed (fries+chicken) | 0.30 | 0.40 | 0.24 | 0.36 | 0.12 | Strong effect on extreme blends |
| Neutral (fries+meatballs) | 0.50 | 0.00 | 0.50 | 0.50 | 0.00 | No effect on balanced blends |
| Carb-skewed (fusilli+fishfingers) | 0.70 | 0.40 | 0.64 | 0.76 | 0.12 | Strong effect works in both directions |
| Slight protein (potatoes+chicken) | 0.45 | 0.10 | 0.44 | 0.46 | 0.03 | Weak effect on nearly-balanced blends |
| Low strength (fries+chicken, 0.5x) | 0.30 | 0.40 | 0.27 | 0.33 | 0.06 | Strength slider scales magnitude |
| High strength (fries+chicken, 2.0x) | 0.30 | 0.40 | 0.18 | 0.42 | 0.24 | Strength slider scales magnitude |

---

## Real-World Interpretation

### Question: "Why would meal size affect macro choices?"

Possible explanations:
1. **Satiety**: Large meals with high carbs digest slower, keeping you fuller longer
2. **Energy**: Small meals don't need as much fuel, so it's worth "spending" that energy on higher-protein choices
3. **Convenience**: Large meals with carbs (like pasta-based pairs) might be more convenient to prepare
4. **Variety**: People want different things at different times; smaller portions might be more "premium" feeling

### Question: "Why is the effect strongest for extreme blends?"

The model assumes:
- **Extreme blends are intentional choices**: If you pick 30% carbs, you're making a deliberate protein choice
- **That choice has a direction**: Meal size can push you along that direction (more or less extreme)
- **Balanced blends are equilibrium**: 50/50 is the "default"; meal size doesn't pull you anywhere

### Question: "How do I test this model?"

1. **Collect pilot data**: Ask people what macros they want at 200 kcal vs 600 kcal for each pair
2. **Compare to model**: Do you see the patterns the model predicts?
3. **Adjust parameters**: 
   - If real shifts are larger, increase `max_adjustment` from 0.15 to 0.2
   - If real shifts follow different patterns, adjust the `get_carb_fraction_base()` values
4. **Iterate**: Refine until model matches reality

---

## Technical Notes

### The Alignment Formula

```
alignment = |carb_fraction - 0.5| * 2
```

This creates a **U-shaped curve**:
- At 0.5 (balanced): alignment = 0
- At 0.3 or 0.7 (skewed): alignment = 0.4
- At 0.0 or 1.0 (pure): alignment = 1.0

Why U-shaped? Because both extremes—pure protein AND pure carbs—represent "committed" choices.

### The Meal-Normalization Formula

```
meal_normalized = (meal_size - SMALL) / (LARGE - SMALL) * 2 - 1
```

This maps:
- 200 kcal → -1
- 400 kcal → 0
- 600 kcal → +1

This makes the effect **symmetric around the midpoint** (400 kcal).

### Clamping to [0, 1]

```python
adjusted = max(0.0, min(1.0, adjusted))
```

This ensures the result stays valid (you can't have negative or >100% carbs).

---

## Questions for Exploration

1. **Inverse pattern**: What if large meals preferred MORE protein? Change the sign in `adjust_carb_fraction()` to `result = base_fraction - meal_normalized * effective_adjustment`

2. **Different threshold**: What if the effect only kicks in beyond a certain alignment? Add a threshold:
   ```python
   if protein_alignment < 0.2:
       effective_adjustment = 0  # No effect for nearly-balanced blends
   ```

3. **Nonlinear scaling**: What if effect compounds? Try `(alignment ** 2)` instead of `alignment` in the adjustment calculation

4. **Personalization**: What if different people have different base fractions? Create a user profile system

5. **Multiple factors**: What if other factors (time of day, activity level) also affect choices?

Feel free to experiment with these modifications in the code!
