import re


BOXES = {"14", "16", "18", "22", "24", "26"}


def normalize_money(value):
    value = value.replace("$", "").replace(",", "").strip()
    value = re.sub(r"\s+", " ", value)

    m = re.fullmatch(r"(\d+)\s+(\d{2})", value)
    if m:
        return f"{m.group(1)}.{m.group(2)}"

    if re.fullmatch(r"\d+\.\d{2}", value):
        return value

    return ""


def is_money_text(text):
    text = text.strip()
    return bool(
        re.fullmatch(r"\d{1,3}(,\d{3})*\.\d{2}", text)
        or re.fullmatch(r"\d+\.\d{2}", text)
        or re.fullmatch(r"\d{1,3}(,\d{3})*\s+\d{2}", text)
        or re.fullmatch(r"\d+\s+\d{2}", text)
    )


def is_dollar_part(text):
    return bool(re.fullmatch(r"\d{1,3}(,\d{3})*|\d+", text.strip()))


def is_cent_part(text):
    return bool(re.fullmatch(r"\d{2}", text.strip()))


def same_row(a, b, tolerance=0.025):
    return abs(a["top"] - b["top"]) <= tolerance


def find_anchors(blocks, text):
    return [
        b for b in blocks
        if b["text"].strip() == text
    ]


def money_candidates_to_right(blocks, anchor, max_x_gap=0.45, y_tolerance=0.035):
    candidates = []

    row_blocks = [
        b for b in blocks
        if b["left"] > anchor["left"]
        and b["left"] - anchor["left"] <= max_x_gap
        and same_row(anchor, b, y_tolerance)
    ]

    row_blocks.sort(key=lambda b: b["left"])

    for b in row_blocks:
        text = b["text"]

        if is_money_text(text):
            val = normalize_money(text)
            if val:
                candidates.append((b["left"], val))

    # Handle split values: 45,692 + 24
    for i in range(len(row_blocks) - 1):
        first = row_blocks[i]["text"]
        second = row_blocks[i + 1]["text"]

        if is_dollar_part(first) and is_cent_part(second):
            val = normalize_money(f"{first} {second}")
            if val:
                candidates.append((row_blocks[i]["left"], val))

    candidates.sort(key=lambda x: x[0])
    return [val for _, val in candidates]


def extract_money_box(blocks, box_number):
    anchors = find_anchors(blocks, box_number)

    for anchor in anchors:
        vals = money_candidates_to_right(blocks, anchor)

        if vals:
            return vals[0]

    return ""


def apply_geometry_fallbacks(mapped, blocks):
    field_map = {
        "14": "box_14_employment_income",
        "16": "box_16_cpp_contributions",
        "18": "box_18_ei_premiums",
        "22": "box_22_income_tax_deducted",
        "24": "box_24_ei_insurable_earnings",
        "26": "box_26_cpp_qpp_pensionable_earnings",
    }

    for box, field in field_map.items():
        if not mapped.get(field):
            val = extract_money_box(blocks, box)
            if val:
                mapped[field] = val

    return mapped