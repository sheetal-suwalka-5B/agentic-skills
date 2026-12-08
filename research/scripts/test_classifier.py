#!/usr/bin/env python3
"""Tests for classifier.py. Run: python -m unittest research/scripts/test_classifier.py"""

import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from classifier import classify


class TieBreakTest(unittest.TestCase):
    def test_tie_goes_to_most_specific_phrase(self):
        # grants: "nih", "grant"; litreview: "systematic review", "meta-analysis".
        # grants sorts first alphabetically, but litreview's phrases are more specific.
        result = classify("NIH grant for a systematic review and meta-analysis")
        self.assertEqual(result["scores"]["grants"], 2)
        self.assertEqual(result["scores"]["litreview"], 2)
        self.assertEqual(result["route_to"], "litreview")

    def test_equal_specificity_tie_goes_to_alphabetically_first(self):
        # pulse: "reddit", "sentiment"; patent: "prior art", "patent".
        # Longest matched phrase is 9 characters for both.
        result = classify("Reddit sentiment on prior art for this patent")
        self.assertEqual(result["scores"]["pulse"], 2)
        self.assertEqual(result["scores"]["patent"], 2)
        self.assertEqual(result["route_to"], "patent")

    def test_single_top_scorer_unaffected(self):
        result = classify("Systematic review of PICO frameworks with a meta-analysis")
        self.assertEqual(result["route_to"], "litreview")


if __name__ == "__main__":
    unittest.main()
