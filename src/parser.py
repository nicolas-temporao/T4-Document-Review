from collections import defaultdict


def build_block_map(blocks: list[dict]) -> dict[str, dict]:
    return {block["Id"]: block for block in blocks if "Id" in block}


def get_text_from_block(block: dict, block_map: dict[str, dict]) -> str:
    text_parts = []

    for relationship in block.get("Relationships", []):
        if relationship.get("Type") != "CHILD":
            continue

        for child_id in relationship.get("Ids", []):
            child = block_map.get(child_id)
            if not child:
                continue

            if child.get("BlockType") == "WORD":
                text_parts.append(child.get("Text", ""))
            elif child.get("BlockType") == "SELECTION_ELEMENT":
                if child.get("SelectionStatus") == "SELECTED":
                    text_parts.append("X")

    return " ".join(part for part in text_parts if part).strip()


def extract_form_key_values(textract_response: dict) -> list[dict]:
    blocks = textract_response.get("Blocks", [])
    block_map = build_block_map(blocks)

    key_blocks = {}
    value_blocks = {}

    for block in blocks:
        if block.get("BlockType") == "KEY_VALUE_SET":
            entity_types = block.get("EntityTypes", [])
            if "KEY" in entity_types:
                key_blocks[block["Id"]] = block
            elif "VALUE" in entity_types:
                value_blocks[block["Id"]] = block

    results = []

    for key_id, key_block in key_blocks.items():
        key_text = get_text_from_block(key_block, block_map)
        value_text = ""
        confidence = float(key_block.get("Confidence", 0.0))

        for relationship in key_block.get("Relationships", []):
            if relationship.get("Type") != "VALUE":
                continue

            for value_id in relationship.get("Ids", []):
                value_block = value_blocks.get(value_id)
                if value_block:
                    value_text = get_text_from_block(value_block, block_map)
                    confidence = min(
                        confidence,
                        float(value_block.get("Confidence", confidence)),
                    )

        if key_text:
            results.append(
                {
                    "key": key_text.strip(),
                    "value": value_text.strip(),
                    "confidence": confidence,
                }
            )

    return results


def extract_lines(textract_response: dict) -> list[str]:
    lines = []
    for block in textract_response.get("Blocks", []):
        if block.get("BlockType") == "LINE":
            text = block.get("Text", "").strip()
            if text:
                lines.append(text)
    return lines
