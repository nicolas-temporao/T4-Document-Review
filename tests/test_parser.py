import unittest

from src.parser import extract_form_key_values, extract_lines


class ParserTests(unittest.TestCase):
    def test_extracts_pair_and_uses_lower_confidence(self):
        response = {"Blocks": [
            {"Id": "k", "BlockType": "KEY_VALUE_SET", "EntityTypes": ["KEY"],
             "Confidence": 98, "Relationships": [
                 {"Type": "CHILD", "Ids": ["kw"]}, {"Type": "VALUE", "Ids": ["v"]}
             ]},
            {"Id": "v", "BlockType": "KEY_VALUE_SET", "EntityTypes": ["VALUE"],
             "Confidence": 91, "Relationships": [{"Type": "CHILD", "Ids": ["vw"]}]},
            {"Id": "kw", "BlockType": "WORD", "Text": "Income"},
            {"Id": "vw", "BlockType": "WORD", "Text": "100.00"},
            {"Id": "line", "BlockType": "LINE", "Text": "Income 100.00"},
        ]}
        self.assertEqual(extract_form_key_values(response), [{
            "key": "Income", "value": "100.00", "confidence": 91.0
        }])
        self.assertEqual(extract_lines(response), ["Income 100.00"])

    def test_missing_confidence_does_not_crash(self):
        response = {"Blocks": [
            {"Id": "k", "BlockType": "KEY_VALUE_SET", "EntityTypes": ["KEY"],
             "Relationships": [{"Type": "CHILD", "Ids": ["w"]}]},
            {"Id": "w", "BlockType": "WORD", "Text": "Year"},
        ]}
        self.assertEqual(extract_form_key_values(response)[0]["confidence"], 0.0)


if __name__ == "__main__":
    unittest.main()
