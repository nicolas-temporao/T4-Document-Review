import unittest

from src.field_rules import normalize_field, normalize_money, sin_has_valid_checksum
from src.validator import validate_t4_data


class FieldRuleTests(unittest.TestCase):
    def test_money_normalization_is_exact_and_non_negative(self):
        self.assertEqual(normalize_money("$45,692 24"), "45692.24")
        self.assertEqual(normalize_money("12"), "12.00")
        self.assertEqual(normalize_money("-1.00"), "")
        self.assertEqual(normalize_money("one hundred"), "")
        for damaged in ("12,50", "12$50", "1,2,345.67", "48,250,00", "2.305"):
            with self.subTest(damaged=damaged):
                self.assertEqual(normalize_money(damaged), "")

    def test_sin_checksum(self):
        self.assertTrue(sin_has_valid_checksum("000000018"))
        self.assertFalse(sin_has_valid_checksum("000000019"))
        self.assertFalse(sin_has_valid_checksum("000000000"))

    def test_account_number_normalization(self):
        self.assertEqual(
            normalize_field("employer_account_number", "000000001 RP 0001"),
            "000000001RP0001",
        )
        self.assertEqual(normalize_field("employer_account_number", "123"), "")


class ValidatorTests(unittest.TestCase):
    def complete_record(self):
        return {
            "tax_year": "2025",
            "employee_last_name": "DOE",
            "employee_first_name": "JANE",
            "employee_sin": "000000018",
            "employer_name": "EXAMPLE INC",
            "province_of_employment": "ON",
            "employment_code": "",
            "box_14_employment_income": "50000.00",
            "box_45_dental_benefits": "1",
        }

    def test_blank_optional_money_boxes_are_valid(self):
        result = validate_t4_data(self.complete_record())
        self.assertFalse(result["needs_review"], result["review_notes"])

    def test_missing_sin_is_allowed_but_bad_checksum_requires_review(self):
        missing = self.complete_record()
        missing["employee_sin"] = ""
        self.assertFalse(validate_t4_data(missing)["needs_review"])

        invalid = self.complete_record()
        invalid["employee_sin"] = "000000019"
        result = validate_t4_data(invalid)
        self.assertTrue(result["filing_ready"])
        self.assertIn("SIN checksum is invalid", result["warnings"][0])

    def test_all_zero_sin_requires_review(self):
        record = self.complete_record()
        record["employee_sin"] = "000000000"
        result = validate_t4_data(record)
        self.assertTrue(result["filing_ready"])
        self.assertIn("SIN checksum is invalid", result["warnings"][0])

    def test_special_employment_code_allows_blank_box_14(self):
        record = self.complete_record()
        record["employment_code"] = "11"
        record["box_14_employment_income"] = ""
        result = validate_t4_data(record)
        self.assertNotIn("Missing box 14 (employment income)", result["review_notes"])


if __name__ == "__main__":
    unittest.main()
