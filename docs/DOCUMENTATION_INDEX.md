# Meal Size Variation Model: Documentation Index

## 📚 Complete Guide to All Resources

This project includes a complete meal size variation model with 2 executable scripts, 1 test suite, 6 documentation files, and 1 CSV export. This index helps you navigate everything.

---

## 🎯 **START HERE** (Pick Your Path)

### Path 1: "Just Show Me" (5 minutes)
1. Read: **[QUICK_REFERENCE.md](QUICK_REFERENCE.md)** - One-page visual guide
2. Run: `pixi run python -m analysis.meal_size_variation` - See interactive plot
3. Done! You understand the model

### Path 2: "I Want Details" (30 minutes)
1. Read: **[MEAL_SIZE_VARIATION_README.md](MEAL_SIZE_VARIATION_README.md)** - Complete overview
2. Read: **[MEAL_SIZE_VARIATION_GUIDE.md](MEAL_SIZE_VARIATION_GUIDE.md)** - Detailed mechanics
3. Run: `pixi run python -m analysis.analyze_meal_variation` - See results
4. Done! You understand everything

### Path 3: "I'm Implementing This" (1 hour)
1. Read: **[IMPLEMENTATION_SUMMARY.md](IMPLEMENTATION_SUMMARY.md)** - What was built
2. Read: **[MEAL_SIZE_VARIATION_EXAMPLES.md](MEAL_SIZE_VARIATION_EXAMPLES.md)** - Concrete scenarios
3. Run: `pixi run python -m unittest tests.test_meal_size_variation -v` - Verify tests
4. Edit: Customize base fractions in scripts
5. Done! You can modify and deploy

---

## 📖 **Documentation Files** (Detailed Reference)

### Quick Reference
📄 **[QUICK_REFERENCE.md](QUICK_REFERENCE.md)** (7 KB)
- **Purpose:** One-page visual guide
- **Contains:** 
  - 60-second quick start
  - Core concept summary
  - All 9 pairs table
  - GUI controls guide
  - Expected results
  - 3 easy customizations
  - Troubleshooting
- **Read if:** You want quick answers without deep explanation

### Main README
📄 **[MEAL_SIZE_VARIATION_README.md](MEAL_SIZE_VARIATION_README.md)** (7.5 KB)
- **Purpose:** Complete overview and usage guide
- **Contains:**
  - Quick start (GUI and analysis)
  - Key concepts (base fraction, alignment, meal size effect)
  - Observed results with interpretation
  - Usage instructions for both scripts
  - Customization guide
  - Testing instructions
  - Data export format
  - Development questions
- **Read if:** You're new to the project and want context

### Detailed Guide
📄 **[MEAL_SIZE_VARIATION_GUIDE.md](MEAL_SIZE_VARIATION_GUIDE.md)** (4.9 KB)
- **Purpose:** Deep dive into model mechanics
- **Contains:**
  - Overview and key concepts
  - Base fractions definition and reasoning
  - Protein axis alignment explanation (with formula)
  - Meal size effect formula and logic
  - Observed patterns and results
  - Usage instructions
  - Customization examples (code snippets)
  - Technical notes
  - Interpretation guidance
- **Read if:** You want to understand the "why" behind the math

### Examples & Walkthroughs
📄 **[MEAL_SIZE_VARIATION_EXAMPLES.md](MEAL_SIZE_VARIATION_EXAMPLES.md)** (8.3 KB)
- **Purpose:** Concrete step-by-step examples
- **Contains:**
  - 5 detailed scenarios with calculations
  - Scenario 1: Protein-skewed pair (fries+chicken)
  - Scenario 2: Neutral pair (fries+meatballs)
  - Scenario 3: Carb-skewed pair (fusilli+fishfingers)
  - Scenario 4: Strength parameter effect
  - Scenario 5: Slight skew (potatoes+chicken)
  - Summary table comparing all scenarios
  - Real-world interpretation questions
  - Testing guidance
  - Technical details and Q&A
  - Exploration ideas
- **Read if:** You learn by example and want to see calculations

### Implementation Summary
📄 **[IMPLEMENTATION_SUMMARY.md](IMPLEMENTATION_SUMMARY.md)** (6.8 KB)
- **Purpose:** Technical overview of what was built
- **Contains:**
  - Files created (3 scripts + 6 docs + 1 CSV)
  - Key features overview
  - Model mechanics summary
  - Usage examples
  - Customization points
  - Validation & testing results
  - Integration notes
  - Next steps
- **Read if:** You're reviewing the implementation or integrating it

### Completion Checklist
📄 **[COMPLETION_CHECKLIST.md](COMPLETION_CHECKLIST.md)** (5.9 KB)
- **Purpose:** Verification that everything works
- **Contains:**
  - Deliverables checklist
  - Code status
  - Documentation status
  - Testing verification
  - Model verification
  - Generated data verification
  - Integration verification
  - Functionality verification
- **Read if:** You want to verify everything was built correctly

---

## 🐍 **Code Files**

### Interactive Visualization
📄 **[analysis/meal_size_variation.py](../analysis/meal_size_variation.py)** (11 KB)
- **Purpose:** Interactive GUI for exploring the model
- **Features:**
  - Tkinter GUI with matplotlib ternary plot
  - Real-time adjustment slider (0-2x strength)
  - Pair selection checkboxes
  - Arrow visualization of shifts
  - Blue/orange dots for different meal sizes
  - Live updates as you adjust
- **Run:** `pixi run python -m analysis.meal_size_variation`
- **Dependencies:** matplotlib, tkinter, numpy

### Analysis Tool
📄 **[analysis/analyze_meal_variation.py](../analysis/analyze_meal_variation.py)** (9 KB)
- **Purpose:** Command-line analysis and batch processing
- **Features:**
  - Analyzes all 9 pairs at both meal sizes
  - Generates summary statistics
  - Exports CSV file
  - Prints detailed table to console
  - Calculates protein percentage changes
  - Computes shift magnitudes
- **Run:** `pixi run python -m analysis.analyze_meal_variation`
- **Output:** Console summary + `outputs/analysis/blend_analysis.csv`
- **Dependencies:** matplotlib, numpy

### Test Suite
📄 **[tests/test_meal_size_variation.py](../tests/test_meal_size_variation.py)** (7.3 KB)
- **Purpose:** Comprehensive unit tests
- **Features:**
  - 15 unit tests (all passing)
  - Tests alignment calculation
  - Tests adjustment logic
  - Tests boundary conditions
  - Tests data consistency
  - Tests with real macronutrient data
- **Run:** `pixi run python -m unittest tests.test_meal_size_variation -v`
- **Result:** 15/15 tests pass ✅
- **Dependencies:** unittest (built-in)

---

## 📊 **Generated Data**

### Analysis Export
📄 **[outputs/analysis/blend_analysis.csv](../outputs/analysis/blend_analysis.csv)**
- **Purpose:** Tabular results for further analysis
- **Content:**
  - 18 data rows (9 pairs × 2 meal sizes)
  - 10 columns: pair, meal_size, carb_fraction, carb_pct, fat_pct, protein_pct, x, y, protein_alignment, shift_magnitude
  - Ready to import into Excel/R/Python for plotting
- **Generated by:** `analyze_meal_variation.py`
- **Updated:** Run analysis script to regenerate

---

## 🗺️ **Navigation by Use Case**

### "I want to see it working"
1. Read: [QUICK_REFERENCE.md](QUICK_REFERENCE.md) (2 min)
2. Run: `pixi run python -m analysis.meal_size_variation` (play with slider)
3. Done! Skip to next use case

### "I want to understand the model"
1. Read: [MEAL_SIZE_VARIATION_README.md](MEAL_SIZE_VARIATION_README.md) (10 min)
2. Read: [MEAL_SIZE_VARIATION_GUIDE.md](MEAL_SIZE_VARIATION_GUIDE.md) (10 min)
3. Done! You understand the core concepts

### "I want to see worked examples"
1. Read: [MEAL_SIZE_VARIATION_EXAMPLES.md](MEAL_SIZE_VARIATION_EXAMPLES.md) (20 min)
2. Done! You can trace through calculations

### "I want to customize it"
1. Read: [MEAL_SIZE_VARIATION_README.md](MEAL_SIZE_VARIATION_README.md) → Customization section
2. Edit: `analysis/meal_size_variation.py` or `analysis/analyze_meal_variation.py`
3. Run: `pixi run python -m analysis.analyze_meal_variation`
4. Done! Your custom version runs

### "I want to verify it's correct"
1. Run: `pixi run python -m unittest tests.test_meal_size_variation -v`
2. Read: [COMPLETION_CHECKLIST.md](COMPLETION_CHECKLIST.md) → Test Results section
3. Done! All 15/15 tests pass ✅

### "I want to validate against real data"
1. Run: `pixi run python -m analysis.analyze_meal_variation`
2. Import: `outputs/analysis/blend_analysis.csv` into Excel/Python
3. Compare: Model predictions vs. your real data
4. Adjust: Base fractions in scripts to fit reality
5. Done! Model is calibrated

### "I want to integrate this into my experiment"
1. Read: [IMPLEMENTATION_SUMMARY.md](IMPLEMENTATION_SUMMARY.md) → Integration section
2. Export: Results from `analyze_meal_variation.py`
3. Use: As baseline predictions in your experiment
4. Collect: Real choices from participants
5. Done! You can compare model vs. reality

---

## 🔍 **Finding Specific Information**

### "How do I run the GUI?"
→ [QUICK_REFERENCE.md](QUICK_REFERENCE.md) or [MEAL_SIZE_VARIATION_README.md](MEAL_SIZE_VARIATION_README.md)

### "What's the formula?"
→ [MEAL_SIZE_VARIATION_GUIDE.md](MEAL_SIZE_VARIATION_GUIDE.md) or [MEAL_SIZE_VARIATION_EXAMPLES.md](MEAL_SIZE_VARIATION_EXAMPLES.md)

### "How do I customize parameters?"
→ [MEAL_SIZE_VARIATION_README.md](MEAL_SIZE_VARIATION_README.md) → Customization section or [QUICK_REFERENCE.md](QUICK_REFERENCE.md)

### "What results should I expect?"
→ [MEAL_SIZE_VARIATION_GUIDE.md](MEAL_SIZE_VARIATION_GUIDE.md) → Results section or [MEAL_SIZE_VARIATION_EXAMPLES.md](MEAL_SIZE_VARIATION_EXAMPLES.md)

### "How do I verify the model is correct?"
→ [COMPLETION_CHECKLIST.md](COMPLETION_CHECKLIST.md) or run tests: `pixi run python -m unittest tests.test_meal_size_variation -v`

### "What files are included?"
→ [IMPLEMENTATION_SUMMARY.md](IMPLEMENTATION_SUMMARY.md) or this index

### "What if something breaks?"
→ [QUICK_REFERENCE.md](QUICK_REFERENCE.md) → Troubleshooting section

---

## 📋 **Document Sizes & Read Times**

| Document | Size | Read Time | Best For |
|----------|------|-----------|----------|
| QUICK_REFERENCE.md | 7 KB | 5 min | Quick answers |
| MEAL_SIZE_VARIATION_README.md | 7.5 KB | 10 min | Overview |
| MEAL_SIZE_VARIATION_GUIDE.md | 4.9 KB | 10 min | Deep dive |
| MEAL_SIZE_VARIATION_EXAMPLES.md | 8.3 KB | 20 min | Learning by example |
| IMPLEMENTATION_SUMMARY.md | 6.8 KB | 10 min | Technical review |
| COMPLETION_CHECKLIST.md | 5.9 KB | 5 min | Verification |
| **Total Documentation** | **40 KB** | **60 min** | **Full understanding** |

---

## 🚀 **Quick Commands**

```bash
# View interactive GUI
pixi run python -m analysis.meal_size_variation

# Generate analysis report
pixi run python -m analysis.analyze_meal_variation

# Run tests (verify everything works)
pixi run python -m unittest tests.test_meal_size_variation -v
```

---

## ✅ **Verification**

- [x] All 6 documentation files created
- [x] All 2 executable scripts created
- [x] All 1 test suite created
- [x] All 1 CSV export created
- [x] 15/15 tests passing
- [x] Cross-linked documentation
- [x] Ready for immediate use

---

## 📞 **Need Help?**

1. **For quick answers:** Read [QUICK_REFERENCE.md](QUICK_REFERENCE.md)
2. **For detailed explanation:** Read [MEAL_SIZE_VARIATION_GUIDE.md](MEAL_SIZE_VARIATION_GUIDE.md)
3. **For examples:** Read [MEAL_SIZE_VARIATION_EXAMPLES.md](MEAL_SIZE_VARIATION_EXAMPLES.md)
4. **For verification:** Run tests or read [COMPLETION_CHECKLIST.md](COMPLETION_CHECKLIST.md)
5. **For integration:** Read [IMPLEMENTATION_SUMMARY.md](IMPLEMENTATION_SUMMARY.md)

---

**Last Updated:** December 10, 2026
**Status:** Complete and ready to use ✅
**All tests passing:** 15/15 ✅
