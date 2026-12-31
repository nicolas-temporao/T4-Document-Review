import unittest

from src.reconciler import reconcile_t4
from src.t4_mapper import map_t4_fields


def visual(value, confidence="high", label_visible=True, evidence="Box and value visible"):
    return {
        "value": value,
        "confidence": confidence,
        "label_visible": label_visible,
        "evidence": evidence,
    }


class ReconcilerTests(unittest.TestCase):
    def test_equal_numbers_require_visible_label_and_evidence(self):
        field = "box_14_employment_income"
        for result in (visual("48250.00", label_visible=False), visual("48250.00", evidence=None), None):
            with self.subTest(result=result):
                final, decisions = reconcile_t4(
                    {field: "48250.00"}, {"status": "ok", "fields": {field: result}}
                )
                self.assertEqual(final[field], "")
                self.assertEqual(decisions[field]["status"], "review")

    def test_agreement_is_accepted_after_normalization(self):
        mapped = {"box_14_employment_income": "45,692.24"}
        verification = {"status": "ok", "fields": {
            "box_14_employment_income": visual("45692.24")
        }}
        final, decisions = reconcile_t4(mapped, verification)
        self.assertEqual(final["box_14_employment_income"], "45692.24")
        self.assertEqual(decisions["box_14_employment_income"]["status"], "accepted")

    def test_conflict_abstains(self):
        mapped = {"box_14_employment_income": "45692.24"}
        verification = {"status": "ok", "fields": {
            "box_14_employment_income": visual("45682.24")
        }}
        final, decisions = reconcile_t4(mapped, verification)
        self.assertEqual(final["box_14_employment_income"], "")
        self.assertIn("conflict", decisions["box_14_employment_income"]["reason"])

    def test_one_source_only_abstains(self):
        mapped = {"employee_sin": ""}
        verification = {"status": "ok", "fields": {"employee_sin": visual("000000018")}}
        final, _ = reconcile_t4(mapped, verification)
        self.assertEqual(final["employee_sin"], "")

    def test_medium_visual_confidence_abstains(self):
        mapped = {"employee_sin": "000000018"}
        verification = {"status": "ok", "fields": {
            "employee_sin": visual("000000018", confidence="medium")
        }}
        final, _ = reconcile_t4(mapped, verification)
        self.assertEqual(final["employee_sin"], "")

    def test_verifier_outage_abstains(self):
        final, decisions = reconcile_t4(
            {"employee_sin": "000000018"},
            {"status": "unavailable", "error": "API unavailable", "fields": {}},
        )
        self.assertEqual(final["employee_sin"], "")
        self.assertEqual(decisions["employee_sin"]["reason"], "API unavailable")


class T4MapperRegressionTests(unittest.TestCase):
    def test_exact_box_pairs_win_over_reading_order(self):
        pairs = [
            {"key": "14", "value": "35,000.00", "confidence": 90},
            {"key": "24", "value": "0.00", "confidence": 90},
            {"key": "26", "value": "35,000.00", "confidence": 90},
        ]
        mapped = map_t4_fields(pairs, [])
        self.assertEqual(mapped["box_14_employment_income"], "35000.00")
        self.assertEqual(mapped["box_24_ei_insurable_earnings"], "0.00")
        self.assertEqual(mapped["box_26_cpp_qpp_pensionable_earnings"], "35000.00")

    def test_employment_code_14_is_valid(self):
        pairs = [{
            "key": "Employment code Code d'emploi",
            "value": "29 14",
            "confidence": 92,
        }]
        self.assertEqual(map_t4_fields(pairs, [])["employment_code"], "14")

    def test_blank_employment_code_does_not_scan_into_box_17(self):
        pairs = [{"key": "Employment code Code d'emploi", "value": "", "confidence": 92}]
        lines = ["29", "17", "0.00"]
        self.assertEqual(map_t4_fields(pairs, lines)["employment_code"], "")

    def test_ocr_zero_fragment_is_normalized(self):
        pairs = [{
            "key": "Employee's CPP contributions",
            "value": "000",
            "confidence": 92,
        }]
        self.assertEqual(map_t4_fields(pairs, [])["box_16_cpp_contributions"], "0.00")


if __name__ == "__main__":
    unittest.main()
