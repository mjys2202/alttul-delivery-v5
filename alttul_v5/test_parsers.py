import unittest
from ai_parser import parse_json
from ocr_parser import extract
class ParserTests(unittest.TestCase):
    def test_json(self): self.assertEqual(parse_json('```json\n{"food_total":32000}\n```')['food_total'],32000)
    def test_invalid(self):
        with self.assertRaises(ValueError): parse_json('{"food_total":true}')
    def test_ocr(self): self.assertEqual(extract('음식 금액 32,000원')['food_total'],32000)
    def test_conflict(self): self.assertIsNone(extract('음식 금액 32,000원\n음식 금액 29,000원')['food_total'])
    def test_unknown(self): self.assertIsNone(extract('알뜰배달 0원')['coupon_discount'])
