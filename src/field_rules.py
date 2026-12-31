import re
from decimal import Decimal, InvalidOperation


MONEY_FIELDS = {
    "box_14_employment_income",
    "box_16_cpp_contributions",
    "box_18_ei_premiums",
    "box_22_income_tax_deducted",
    "box_24_ei_insurable_earnings",
    "box_26_cpp_qpp_pensionable_earnings",
}

VERIFIED_FIELDS = (
    "tax_year",
    "employee_last_name",
    "employee_first_name",
    "employee_sin",
    "employer_name",
    "employer_account_number",
    "province_of_employment",
    "employment_code",
    "box_14_employment_income",
    "box_16_cpp_contributions",
    "box_18_ei_premiums",
    "box_22_income_tax_deducted",
    "box_24_ei_insurable_earnings",
    "box_26_cpp_qpp_pensionable_earnings",
    "box_45_dental_benefits",
)

FILING_FIELDS = (
    "tax_year",
    "province_of_employment",
    "employment_code",
    "box_14_employment_income",
    "box_16_cpp_contributions",
    "box_18_ei_premiums",
    "box_22_income_tax_deducted",
    "box_24_ei_insurable_earnings",
    "box_26_cpp_qpp_pensionable_earnings",
    "box_45_dental_benefits",
)

PROVINCES = {"AB", "BC", "MB", "NB", "NL", "NS", "NT", "NU", "ON", "PE", "QC", "SK", "YT"}
EMPLOYMENT_CODES = {"11", "12", "13", "14", "15", "16", "17"}


def normalize_money(value) -> str:
    if value is None:
        return ""
    text = str(value).strip().removeprefix("$").strip()
    # Never turn an ambiguous decimal comma or damaged grouping into a larger amount.
    if not re.fullmatch(r"(?:[0-9]+|[0-9]{1,3}(?:,[0-9]{3})+)(?:\.[0-9]{1,2}|\s+[0-9]{2})?", text):
        return ""
    text = text.replace(",", "")
    text = re.sub(r"\s+", " ", text)
    split_cents = re.fullmatch(r"(\d+)\s+(\d{2})", text)
    if split_cents:
        text = f"{split_cents.group(1)}.{split_cents.group(2)}"
    if not re.fullmatch(r"\d+(?:\.\d{1,2})?", text):
        return ""
    try:
        amount = Decimal(text)
    except InvalidOperation:
        return ""
    if amount < 0:
        return ""
    return f"{amount:.2f}"


def normalize_field(field: str, value) -> str:
    if value is None:
        return ""
    text = " ".join(str(value).strip().split())
    if not text:
        return ""
    if field in MONEY_FIELDS:
        return normalize_money(text)
    if field == "employee_sin":
        digits = re.sub(r"\D", "", text)
        return digits if len(digits) == 9 else ""
    if field == "tax_year":
        return text if re.fullmatch(r"20\d{2}", text) else ""
    if field == "province_of_employment":
        upper = text.upper()
        return upper if upper in PROVINCES else ""
    if field == "employment_code":
        return text if text in EMPLOYMENT_CODES else ""
    if field == "box_45_dental_benefits":
        return text if text in {"1", "2", "3", "4", "5"} else ""
    if field == "employer_account_number":
        compact = re.sub(r"[\s-]", "", text).upper()
        return compact if re.fullmatch(r"\d{9}RP\d{4}", compact) else ""
    return text


def sin_has_valid_checksum(value: str) -> bool:
    if not re.fullmatch(r"\d{9}", value or ""):
        return False
    if len(set(value)) == 1:
        return False
    total = 0
    for index, char in enumerate(value):
        digit = int(char)
        if index % 2:
            digit *= 2
            digit = digit // 10 + digit % 10
        total += digit
    return total % 10 == 0
