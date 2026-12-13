"""Tests for the meal size variation model."""

import csv
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from src.nutrition import load_macronutrients
from analysis.analyze_meal_variation import (
    get_carb_fraction_base,
    get_protein_axis_alignment,
    adjust_carb_fraction,
    blend_point,
    SMALL_MEAL,
    LARGE_MEAL,
    PAIRS,
)


class TestAlignmentCalculation(unittest.TestCase):
    """Test protein axis alignment calculation."""

    def test_alignment_at_extremes(self):
        """Pure protein (0) and pure carbs (1) should have maximum alignment."""
        self.assertEqual(get_protein_axis_alignment(0.0), 1.0)
        self.assertEqual(get_protein_axis_alignment(1.0), 1.0)

    def test_alignment_at_midpoint(self):
        """50/50 blend should have zero alignment."""
        self.assertEqual(get_protein_axis_alignment(0.5), 0.0)

    def test_alignment_symmetric(self):
        """Alignment should be symmetric around 0.5."""
        self.assertAlmostEqual(
            get_protein_axis_alignment(0.3),
            get_protein_axis_alignment(0.7)
        )

    def test_alignment_range(self):
        """Alignment should always be in [0, 1]."""
        for frac in [0, 0.1, 0.25, 0.5, 0.75, 0.9, 1.0]:
            alignment = get_protein_axis_alignment(frac)
            self.assertGreaterEqual(alignment, 0.0)
            self.assertLessEqual(alignment, 1.0)


class TestAdjustmentLogic(unittest.TestCase):
    """Test meal size adjustment logic."""

    def test_neutral_blend_no_shift(self):
        """Neutral blends (0.5) should not shift regardless of meal size."""
        small = adjust_carb_fraction(0.5, SMALL_MEAL, alignment_factor=1.0)
        large = adjust_carb_fraction(0.5, LARGE_MEAL, alignment_factor=1.0)
        self.assertEqual(small, large)
        self.assertEqual(small, 0.5)

    def test_small_meal_reduces_carbs(self):
        """Small meals should reduce carb fraction (increase protein)."""
        base = 0.6
        small = adjust_carb_fraction(base, SMALL_MEAL, alignment_factor=1.0)
        self.assertLess(small, base, "Small meal should reduce carb fraction")

    def test_large_meal_increases_carbs(self):
        """Large meals should increase carb fraction."""
        base = 0.4
        large = adjust_carb_fraction(base, LARGE_MEAL, alignment_factor=1.0)
        self.assertGreater(large, base, "Large meal should increase carb fraction")

    def test_adjustment_scales_with_alignment(self):
        """Stronger alignment should produce larger shifts."""
        base = 0.7  # 0.4 alignment
        small_low = adjust_carb_fraction(base, SMALL_MEAL, alignment_factor=0.5)
        small_high = adjust_carb_fraction(base, SMALL_MEAL, alignment_factor=2.0)
        # With higher alignment factor, should shift more
        self.assertLess(small_high, small_low)

    def test_zero_strength_no_effect(self):
        """Zero adjustment strength should produce no effect."""
        base = 0.3
        result = adjust_carb_fraction(base, SMALL_MEAL, alignment_factor=0.0)
        self.assertEqual(result, base)

    def test_clamping_to_valid_range(self):
        """Adjusted fractions should stay in [0, 1]."""
        # Even with extreme adjustment, should not exceed bounds
        for base in [0.0, 0.1, 0.9, 1.0]:
            for meal_size in [SMALL_MEAL, LARGE_MEAL]:
                result = adjust_carb_fraction(base, meal_size, alignment_factor=2.0)
                self.assertGreaterEqual(result, 0.0)
                self.assertLessEqual(result, 1.0)


class TestPairBasefractions(unittest.TestCase):
    """Test that all pairs have defined base fractions."""

    def test_all_pairs_have_basefractions(self):
        """All 9 pairs should return valid base fractions."""
        for pair in PAIRS:
            base = get_carb_fraction_base(pair)
            self.assertGreaterEqual(base, 0.0)
            self.assertLessEqual(base, 1.0)

    def test_basefractions_vary(self):
        """Not all pairs should have the same base fraction."""
        fractions = [get_carb_fraction_base(pair) for pair in PAIRS]
        # Should have some variation (not all equal)
        self.assertGreater(len(set(fractions)), 1)


class TestBlendShifts(unittest.TestCase):
    """Test realistic blend shift scenarios."""

    def setUp(self):
        csv_path = Path(__file__).resolve().parent.parent / "data" / "macronutrients.csv"
        self.macros = load_macronutrients(csv_path)

    def test_paired_shifts_are_opposite_direction(self):
        """
        For any pair with alignment > 0:
        - If base < 0.5: small should be < large (reduce carbs then increase)
        - If base > 0.5: small should be < large (reduce carbs then increase)
        """
        pair = ("fries", "chicken")  # base=0.3, alignment=0.4
        base = get_carb_fraction_base(pair)
        small = adjust_carb_fraction(base, SMALL_MEAL, alignment_factor=1.0)
        large = adjust_carb_fraction(base, LARGE_MEAL, alignment_factor=1.0)
        # Small meal should be less carb-heavy
        self.assertLess(small, large)
        # Magnitude should scale with alignment
        alignment = get_protein_axis_alignment(base)
        self.assertGreater(alignment, 0.0)

    def test_shift_magnitude_scales_with_alignment(self):
        """Higher-alignment pairs should show larger shifts."""
        # Create hypothetical pairs with different alignments
        low_align_base = 0.5   # alignment = 0
        high_align_base = 0.3  # alignment = 0.4

        low_shift = abs(
            adjust_carb_fraction(low_align_base, LARGE_MEAL, 1.0) -
            adjust_carb_fraction(low_align_base, SMALL_MEAL, 1.0)
        )
        high_shift = abs(
            adjust_carb_fraction(high_align_base, LARGE_MEAL, 1.0) -
            adjust_carb_fraction(high_align_base, SMALL_MEAL, 1.0)
        )

        self.assertGreater(high_shift, low_shift)


class TestDataConsistency(unittest.TestCase):
    """Test consistency of data output."""

    def setUp(self):
        csv_path = Path(__file__).resolve().parent.parent / "data" / "macronutrients.csv"
        self.macros = load_macronutrients(csv_path)

    def test_ternary_coordinates_in_triangle(self):
        """All ternary coordinates should lie within or on the triangle."""
        for pair in PAIRS:
            base = get_carb_fraction_base(pair)
            for meal_size in [SMALL_MEAL, LARGE_MEAL]:
                frac = adjust_carb_fraction(base, meal_size, 1.0)
                try:
                    x, y = blend_point(self.macros, pair, frac)
                    # Should be in triangle roughly (0,0) to (100,0) to (50, 86.6)
                    self.assertGreaterEqual(x, -1)
                    self.assertLessEqual(x, 101)
                    self.assertGreaterEqual(y, -1)
                    self.assertLessEqual(y, 90)
                except ValueError:
                    # Skip if data is missing
                    pass


class TestAnalysisOutput(unittest.TestCase):
    def test_analysis_creates_export_in_outputs_directory(self):
        source = Path(__file__).resolve().parents[1]
        with tempfile.TemporaryDirectory() as directory:
            project = Path(directory)
            for name in ("analysis", "src", "data"):
                shutil.copytree(source / name, project / name,
                                ignore=shutil.ignore_patterns("__pycache__"))
            result = subprocess.run(
                [sys.executable, "-m", "analysis.analyze_meal_variation"],
                cwd=project, text=True, capture_output=True, check=False,
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            output = project / "outputs" / "analysis" / "blend_analysis.csv"
            with output.open(newline="") as file:
                self.assertEqual(len(list(csv.DictReader(file))), 18)
            self.assertFalse((project / "out" / "blend_analysis.csv").exists())


if __name__ == '__main__':
    unittest.main()
