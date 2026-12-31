import unittest

from src.geometry_parser import build_geometry_blocks


class GeometryParserTests(unittest.TestCase):
    def test_line_blocks_are_not_duplicated_with_words(self):
        response = {"Blocks": [
            {"BlockType": "LINE", "Text": "44", "Geometry": {"BoundingBox": {}}},
            {"BlockType": "WORD", "Text": "44", "Geometry": {"BoundingBox": {}}},
        ]}
        blocks = build_geometry_blocks(response)
        self.assertEqual(len(blocks), 1)
        self.assertEqual(blocks[0]["type"], "WORD")


if __name__ == "__main__":
    unittest.main()
