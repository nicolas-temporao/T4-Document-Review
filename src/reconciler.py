from src.field_rules import VERIFIED_FIELDS, normalize_field


def reconcile_t4(rule_mapping: dict, verification: dict) -> tuple[dict, dict]:
    """Accept a field only when independent OCR/rules and visual verification agree."""
    final = dict(rule_mapping)
    decisions = {}
    verifier_ok = verification.get("status") == "ok"
    visual_fields = verification.get("fields", {}) if verifier_ok else {}

    for field in VERIFIED_FIELDS:
        rule_value = normalize_field(field, rule_mapping.get(field, ""))
        visual = visual_fields.get(field, {}) if isinstance(visual_fields, dict) else {}
        if not isinstance(visual, dict):
            visual = {}
        visual_value = normalize_field(field, visual.get("value", ""))
        visually_certain = (
            visual.get("confidence") == "high"
            and visual.get("label_visible") is True
            and isinstance(visual.get("evidence"), str)
            and bool(visual["evidence"].strip())
        )

        if rule_value and visually_certain and visual_value == rule_value:
            final[field] = rule_value
            status = "accepted"
            reason = "Independent OCR/rules and visual verification agree"
        else:
            final[field] = ""
            status = "review"
            if not verifier_ok:
                reason = verification.get("error", "Visual verification unavailable")
            elif rule_value and visual_value and rule_value != visual_value:
                reason = "OCR/rules and visual verification conflict"
            elif not rule_value and visual_value:
                reason = "Visual value lacks independent OCR/rules agreement"
            elif rule_value and not visually_certain:
                reason = "OCR/rules value was not visually verified with high confidence"
            else:
                reason = "No independently verified value"

        decisions[field] = {
            "status": status,
            "reason": reason,
            "rule_value": rule_value,
            "visual_value": visual_value if visually_certain else "",
        }

    return final, decisions
