def build_geometry_blocks(response):
    blocks = []

    for block in response.get("Blocks", []):
        # LINE and WORD blocks duplicate the same visible content. Mixing them can
        # fabricate values such as 44.44 from two copies of the box-44 label.
        if block.get("BlockType") != "WORD":
            continue

        box = block.get("Geometry", {}).get("BoundingBox", {})

        blocks.append({
            "text": block.get("Text", "").strip(),
            "type": block.get("BlockType"),
            "left": box.get("Left", 0),
            "top": box.get("Top", 0),
            "width": box.get("Width", 0),
            "height": box.get("Height", 0),
            "right": box.get("Left", 0) + box.get("Width", 0),
            "bottom": box.get("Top", 0) + box.get("Height", 0),
        })

    return blocks
