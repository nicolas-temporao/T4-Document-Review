from datetime import date

from src.field_rules import MONEY_FIELDS, normalize_money, sin_has_valid_checksum


REQUIRED_IDENTITY_FIELDS = {
    "tax_year": "Missing tax year",
    "province_of_employment": "Missing province of employment",
}

FILING_DECISION_FIELDS = MONEY_FIELDS | {
    "tax_year",
    "province_of_employment",
    "employment_code",
    "box_45_dental_benefits",
}


def is_valid_money(value):
    return bool(value) and normalize_money(value) == value


def is_valid_sin(value):
    return sin_has_valid_checksum(value)


def to_float(value):
    return float(value) if is_valid_money(value) else None


def validate_t4_data(data, decisions=None):
    notes = []
    warnings = []

    for field, message in REQUIRED_IDENTITY_FIELDS.items():
        if not data.get(field):
            notes.append(message)

    year_text = data.get("tax_year", "")
    if year_text:
        year = int(year_text)
        if year < 1980 or year > date.today().year:
            notes.append("Tax year is outside the supported range")

    sin = data.get("employee_sin", "")
    if sin and not is_valid_sin(sin):
        warnings.append("SIN checksum is invalid; identity fields are not used for box-entry readiness")

    employment_code = data.get("employment_code", "")
    box14_required = employment_code not in {"11", "12", "13", "17"}
    if box14_required and not data.get("box_14_employment_income"):
        notes.append("Missing box 14 (employment income)")

    for field in MONEY_FIELDS:
        value = data.get(field, "")
        if value and not is_valid_money(value):
            notes.append(f"Invalid {field} format")

    if year_text and int(year_text) >= 2023 and not data.get("box_45_dental_benefits"):
        notes.append("Missing box 45 dental benefits code for a 2023-or-later T4")

    box14 = to_float(data.get("box_14_employment_income", ""))
    box16 = to_float(data.get("box_16_cpp_contributions", ""))
    box24 = to_float(data.get("box_24_ei_insurable_earnings", ""))
    box26 = to_float(data.get("box_26_cpp_qpp_pensionable_earnings", ""))

    if box24 is not None and box16 is not None and box24 == box16 != 0:
        notes.append("Box 24 suspiciously matches box 16")
    if box24 is not None and box14 is not None and box24 != 0 and box14 > 0 and box24 < box14 * 0.2:
        notes.append("Box 24 suspiciously small relative to box 14")
    if box26 is not None and box14 is not None and box26 > box14 * 1.25:
        notes.append("Box 26 suspiciously larger than box 14")

    if decisions:
        for field, decision in decisions.items():
            if field in FILING_DECISION_FIELDS and decision.get("status") == "review" and (
                decision.get("rule_value") or decision.get("visual_value")
            ):
                notes.append(f"{field}: {decision['reason']}")

    notes = list(dict.fromkeys(notes))
    warnings = list(dict.fromkeys(warnings))
    return {
        "filing_ready": not notes,
        "needs_review": bool(notes),
        "review_notes": notes,
        "has_warnings": bool(warnings),
        "warnings": warnings,
    }
