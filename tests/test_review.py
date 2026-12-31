import unittest

from src.review import sample


class ReviewTests(unittest.TestCase):
    def test_offline_sample_shows_disagreement_and_missing_label(self):
        decisions = sample()["decisions"]
        flagged = {key: result for key, result in decisions.items() if result["status"] == "review"}
        self.assertEqual(len(flagged), 2)
        self.assertIn("conflict", flagged["box_16_cpp_contributions"]["reason"])
        self.assertEqual(flagged["box_22_income_tax_deducted"]["visual_value"], "")
        self.assertEqual(decisions["box_14_employment_income"]["status"], "accepted")
