import re
from src.field_rules import EMPLOYMENT_CODES


BOX_ANCHORS = {"10", "12", "14", "16", "16A", "17", "17A", "18", "20", "22", "24", "26", "28", "29", "44", "45", "46", "50", "52", "54", "55", "56"}
PROVINCES = {"AB", "BC", "MB", "NB", "NL", "NS", "NT", "NU", "ON", "PE", "QC", "SK", "YT"}


def normalize_text(value):
    return " ".join(value.lower().strip().split())


def normalize_money(value):
    value = value.replace("$", "").strip()
    value = re.sub(r"\s+", " ", value)

    m = re.fullmatch(r"(\d{1,3}(?:,\d{3})*)\s+(\d{2})", value)
    if m:
        return f"{m.group(1).replace(',', '')}.{m.group(2)}"

    m = re.fullmatch(r"(\d{1,3}(?:,\d{3})*)\.(\d{2})", value)
    if m:
        return f"{m.group(1).replace(',', '')}.{m.group(2)}"

    m = re.fullmatch(r"(\d+)\s+(\d{2})", value)
    if m:
        return f"{m.group(1)}.{m.group(2)}"

    if re.fullmatch(r"\d+\.\d{2}", value):
        return value

    return value.replace(",", "")


def clean_sin(value):
    digits = re.sub(r"\D", "", value)
    return digits if len(digits) == 9 else ""


def is_valid_money_value(value):
    return bool(re.fullmatch(r"\d+\.\d{2}", value))


def money_to_float(value):
    if not is_valid_money_value(value):
        return None
    return float(value)


def is_zeroish_fragment(value):
    stripped = value.strip().replace(",", "")
    return stripped in {"0", "00", "000", "0000", "00000"}


def parse_employee(raw):
    parts = raw.split()
    if len(parts) < 2:
        return {}

    return {
        "employee_last_name": parts[0],
        "employee_first_name": parts[1],
        "employee_address_full": " ".join(parts[2:]),
    }


def split_name_and_address(raw):
    parts = raw.split()
    if not parts:
        return "", ""

    street_start = None
    for i, part in enumerate(parts):
        if re.fullmatch(r"\d+[A-Za-z\-\/\.]*", part):
            street_start = i
            break

    if street_start is None:
        return raw.strip(), ""

    return " ".join(parts[:street_start]).strip(), " ".join(parts[street_start:]).strip()


def clean_province_value(value):
    value = value.strip()
    m = re.fullmatch(r"\d+\s+([A-Z]{2})", value)
    if m:
        return m.group(1)
    return value if value in PROVINCES else ""


def clean_dental_value(value):
    value = value.strip()
    m = re.fullmatch(r"45\s+(.+)", value)
    if m:
        return m.group(1).strip()
    return value


def is_anchor_like(line):
    return line.strip() in BOX_ANCHORS


def is_plain_integer_money_part(line):
    return bool(re.fullmatch(r"\d{1,3}(,\d{3})*|\d+", line.strip()))


def is_two_digit_cents(line):
    return bool(re.fullmatch(r"\d{2}", line.strip()))


def is_money_line(line):
    return bool(re.fullmatch(r"\d{1,3}(,\d{3})*\.\d{2}|\d+\.\d{2}", line.strip()))


def is_sin_line(line):
    return len(re.sub(r"\D", "", line)) == 9


def looks_like_name_token(line):
    line = line.strip()
    if not line or line in PROVINCES:
        return False
    return bool(re.fullmatch(r"[A-Z][A-Z' -]*", line))


def combine_money_parts(integer_part, cents_part):
    dollars = integer_part.replace(",", "").strip()
    cents = cents_part.strip()
    if re.fullmatch(r"\d+", dollars) and re.fullmatch(r"\d{2}", cents):
        return f"{dollars}.{cents}"
    return ""


def clean_candidate_money(candidate):
    value = normalize_money(candidate)
    if is_zeroish_fragment(value):
        return ""
    return value if is_valid_money_value(value) else ""


def find_next_matching_line(lines, anchor, matcher, max_lookahead=6, reject_anchors=True):
    for i, line in enumerate(lines):
        if line.strip() != anchor:
            continue

        for j in range(i + 1, min(i + 1 + max_lookahead, len(lines))):
            candidate = lines[j].strip()

            if not candidate:
                continue

            if reject_anchors and is_anchor_like(candidate):
                continue

            if matcher(candidate):
                return candidate
        return ""

    return ""


def find_employment_code(lines):
    for i, line in enumerate(lines):
        if line.strip() != "29":
            continue

        for j in range(i + 1, min(i + 8, len(lines))):
            candidate = lines[j].strip()
            if not re.fullmatch(r"\d{1,2}", candidate):
                continue
            if candidate in EMPLOYMENT_CODES:
                return candidate
        return ""
    return ""


def find_employee_name_fallback(lines):
    surname = ""
    first_name = ""

    for i, line in enumerate(lines):
        if "employee's name and address" in line.lower():
            for j in range(i + 1, min(i + 25, len(lines))):
                candidate = lines[j].strip()

                if candidate in PROVINCES:
                    continue
                if re.fullmatch(r"[A-Z]\d[A-Z]\d[A-Z]\d", candidate.replace(" ", "")):
                    continue
                if re.fullmatch(r"\d+", candidate):
                    continue

                if not surname and looks_like_name_token(candidate):
                    surname = candidate
                    continue

                if surname and not first_name and looks_like_name_token(candidate):
                    first_name = candidate
                    break

    return surname, first_name


def iter_money_candidates_after_index(lines, start_idx, max_lookahead=14):
    candidates = []

    for j in range(start_idx + 1, min(start_idx + 1 + max_lookahead, len(lines))):
        candidate = lines[j].strip()
        if not candidate:
            continue
        if is_anchor_like(candidate):
            continue

        if is_money_line(candidate):
            cleaned = clean_candidate_money(candidate)
            if cleaned:
                candidates.append(cleaned)
                continue

        if is_plain_integer_money_part(candidate):
            if j + 1 < len(lines):
                next_line = lines[j + 1].strip()
                if is_two_digit_cents(next_line):
                    combined = combine_money_parts(candidate, next_line)
                    cleaned = clean_candidate_money(combined)
                    if cleaned:
                        candidates.append(cleaned)
                        continue

            cleaned = clean_candidate_money(candidate)
            if cleaned:
                candidates.append(cleaned)

    return candidates


def find_amount_after_anchor(lines, anchor, max_lookahead=14):
    for i, line in enumerate(lines):
        if line.strip() != anchor:
            continue

        candidates = iter_money_candidates_after_index(lines, i, max_lookahead=max_lookahead)
        return candidates[0] if candidates else ""

    return ""


def find_amount_near_label(lines, label_substrings, max_lookahead=16):
    lowered = [line.lower() for line in lines]

    for i, line in enumerate(lowered):
        if any(label in line for label in label_substrings):
            candidates = iter_money_candidates_after_index(lines, i, max_lookahead=max_lookahead)
            if candidates:
                return candidates[0]
    return ""


def find_best_box24(lines):
    # Prefer label-based candidates
    label_candidates = []
    lowered = [line.lower() for line in lines]

    for i, line in enumerate(lowered):
        if "ei insurable earnings" in line or "gains assurables d'ae" in line:
            label_candidates.extend(iter_money_candidates_after_index(lines, i, max_lookahead=16))

    # Then anchor-based candidates
    anchor_candidates = []
    for i, line in enumerate(lines):
        if line.strip() == "24":
            # Skip the "24" that is obviously the cents part of box 14
            if i > 0 and is_plain_integer_money_part(lines[i - 1].strip()):
                continue
            anchor_candidates.extend(iter_money_candidates_after_index(lines, i, max_lookahead=12))

    candidates = label_candidates + [c for c in anchor_candidates if c not in label_candidates]

    if not candidates:
        return ""

    # Prefer earnings-like values over contribution-like values.
    # Sort by numeric size descending.
    parsed = []
    for c in candidates:
        val = money_to_float(c)
        if val is not None:
            parsed.append((val, c))

    if not parsed:
        return ""

    parsed.sort(reverse=True)
    return parsed[0][1]


def assign_money_field(mapped, field_name, raw_value):
    if re.fullmatch(r"0+", raw_value.replace(" ", "").strip()):
        mapped[field_name] = "0.00"
        return
    cleaned = normalize_money(raw_value)
    if cleaned and not is_zeroish_fragment(cleaned) and is_valid_money_value(cleaned):
        mapped[field_name] = cleaned


def map_t4_fields(form_pairs, lines):
    mapped = {
        "tax_year": "",
        "employee_last_name": "",
        "employee_first_name": "",
        "employee_address_full": "",
        "employee_sin": "",
        "employer_name": "",
        "employer_address_full": "",
        "employer_account_number": "",
        "province_of_employment": "",
        "employment_code": "",
        "box_14_employment_income": "",
        "box_16_cpp_contributions": "",
        "box_18_ei_premiums": "",
        "box_22_income_tax_deducted": "",
        "box_24_ei_insurable_earnings": "",
        "box_26_cpp_qpp_pensionable_earnings": "",
        "box_45_dental_benefits": "",
    }
    employment_code_field_seen = False

    for pair in form_pairs:
        key = normalize_text(pair["key"])
        value = pair["value"].strip()

        if "employment code" in key or key == "29":
            employment_code_field_seen = True

        if not value:
            continue

        exact_box_fields = {
            "14": "box_14_employment_income",
            "16": "box_16_cpp_contributions",
            "18": "box_18_ei_premiums",
            "22": "box_22_income_tax_deducted",
            "24": "box_24_ei_insurable_earnings",
            "26": "box_26_cpp_qpp_pensionable_earnings",
        }
        if key in exact_box_fields:
            assign_money_field(mapped, exact_box_fields[key], value)
            continue

        if "employment income" in key or "revenus d'emploi" in key:
            assign_money_field(mapped, "box_14_employment_income", value)

        elif "employee's cpp contributions" in key or "cotisations de l'employé au rpc" in key:
            cleaned = re.sub(r"^\s*16\s+", "", value.strip())
            assign_money_field(mapped, "box_16_cpp_contributions", cleaned)

        elif "employee's ei premiums" in key or "cotisations de l'employé à l'ae" in key:
            cleaned = re.sub(r"^\s*18\s+", "", value.strip())
            assign_money_field(mapped, "box_18_ei_premiums", cleaned)

        elif key == "22":
            assign_money_field(mapped, "box_22_income_tax_deducted", value)

        elif "ei insurable earnings" in key or "gains assurables d'ae" in key:
            assign_money_field(mapped, "box_24_ei_insurable_earnings", value)

        elif "cpp/qpp pensionable earnings" in key or "gains ouvrant droit à pension" in key:
            assign_money_field(mapped, "box_26_cpp_qpp_pensionable_earnings", value)

        elif "employee's name and address" in key:
            mapped.update(parse_employee(value))

        elif "employer's name" in key:
            lower_value = value.lower()
            if not any(word in lower_value for word in ["legal", "mailing", "postal code", "city, province"]):
                employer_name, employer_address = split_name_and_address(value)
                mapped["employer_name"] = employer_name
                mapped["employer_address_full"] = employer_address

        elif "social insurance number" in key:
            mapped["employee_sin"] = clean_sin(value)

        elif "province of employment" in key:
            province = clean_province_value(value)
            if province:
                mapped["province_of_employment"] = province

        elif "employment code" in key:
            code_match = re.search(r"\b\d{1,2}\b$", value)
            if code_match:
                code = code_match.group()
                if code in EMPLOYMENT_CODES:
                    mapped["employment_code"] = code

        elif "dental" in key:
            mapped["box_45_dental_benefits"] = clean_dental_value(value)

        elif "account number" in key:
            mapped["employer_account_number"] = value.strip()

    for line in lines:
        year_match = re.search(r"\b20\d{2}\b", line)
        if year_match:
            mapped["tax_year"] = year_match.group()
            break

    if not mapped["box_14_employment_income"]:
        mapped["box_14_employment_income"] = (
            find_amount_near_label(lines, ["employment income", "revenus d'emploi"], max_lookahead=18)
            or find_amount_after_anchor(lines, "14", max_lookahead=18)
        )

    if not mapped["box_16_cpp_contributions"]:
        mapped["box_16_cpp_contributions"] = (
            find_amount_near_label(
                lines,
                ["employee's cpp contributions", "cotisations de l'employé au rpc"],
                max_lookahead=14,
            )
            or find_amount_after_anchor(lines, "16", max_lookahead=14)
        )

    if not mapped["box_18_ei_premiums"]:
        mapped["box_18_ei_premiums"] = (
            find_amount_near_label(
                lines,
                ["employee's ei premiums", "cotisations de l'employé à l'ae"],
                max_lookahead=14,
            )
            or find_amount_after_anchor(lines, "18", max_lookahead=14)
        )

    if not mapped["box_22_income_tax_deducted"]:
        mapped["box_22_income_tax_deducted"] = (
            find_amount_near_label(lines, ["income tax deducted", "impôt sur le revenu retenu"], max_lookahead=14)
            or find_amount_after_anchor(lines, "22", max_lookahead=14)
        )

    if not mapped["box_24_ei_insurable_earnings"]:
        mapped["box_24_ei_insurable_earnings"] = find_best_box24(lines)

    if not mapped["box_26_cpp_qpp_pensionable_earnings"]:
        mapped["box_26_cpp_qpp_pensionable_earnings"] = (
            find_amount_near_label(
                lines,
                ["cpp/qpp pensionable earnings", "gains ouvrant droit à pension"],
                max_lookahead=14,
            )
            or find_amount_after_anchor(lines, "26", max_lookahead=14)
        )

    if not mapped["employee_sin"]:
        val = find_next_matching_line(lines, "12", is_sin_line, max_lookahead=8)
        if val:
            mapped["employee_sin"] = clean_sin(val)

    if not mapped["province_of_employment"]:
        val = find_next_matching_line(lines, "10", lambda x: x.strip() in PROVINCES, max_lookahead=6)
        if val:
            mapped["province_of_employment"] = val.strip()

    if not mapped["employment_code"] and not employment_code_field_seen:
        mapped["employment_code"] = find_employment_code(lines)

    if not mapped["box_45_dental_benefits"]:
        val = find_next_matching_line(lines, "45", lambda x: x.strip() in {"0", "1", "2", "Y", "N"}, max_lookahead=4)
        if val:
            mapped["box_45_dental_benefits"] = val.strip()

    if not mapped["employee_last_name"] or not mapped["employee_first_name"]:
        surname, first_name = find_employee_name_fallback(lines)
        if surname and not mapped["employee_last_name"]:
            mapped["employee_last_name"] = surname
        if first_name and not mapped["employee_first_name"]:
            mapped["employee_first_name"] = first_name

    return mapped
