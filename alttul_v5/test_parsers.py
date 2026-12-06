import unittest
from ai_parser import parse_json
from ocr_parser import extract, extract_images
class ParserTests(unittest.TestCase):
    def test_json(self): self.assertEqual(parse_json('```json\n{"food_total":32000}\n```')['food_total'],32000)
    def test_invalid(self):
        with self.assertRaises(ValueError): parse_json('{"food_total":true}')
    def test_ocr(self): self.assertEqual(extract('음식 금액 32,000원')['food_total'],32000)
    def test_conflict(self): self.assertIsNone(extract('음식 금액 32,000원\n음식 금액 29,000원')['food_total'])
    def test_unknown(self): self.assertIsNone(extract('알뜰배달 0원')['coupon_discount'])

    def test_coupon(self):
        result=extract_images([{'text':'18,000원 이상 쿠폰\n쿠폰 할인 3,000원\n배민클럽 할인 -4,100원','delivery':[]}])
        self.assertEqual(result['coupon_discount'],3000)
        self.assertEqual(result['coupon_minimum'],18000)
    def test_club_not_coupon(self):
        self.assertIsNone(extract_images([{'text':'배민클럽 할인 -4,100원','delivery':[]}])['coupon_discount'])

    def test_defaults(self):
        from delivery_defaults import normalize
        d=normalize({'delivery':[{'name':'알뜰배달','displayed':0},{'name':'한집배달','displayed':1000},{'name':'가게배달','displayed':3600},{'name':'픽업','displayed':0}]})['delivery']
        self.assertEqual([x['member'] for x in d],[0,1000,3600,0])
        self.assertIsNone(d[0].get('regular'))
    def test_explicit_override(self):
        from delivery_defaults import normalize
        self.assertEqual(normalize({'delivery':[{'name':'한집배달','member':2000}]})['delivery'][0]['member'],2000)
    def test_absent_method(self):
        from delivery_defaults import normalize
        self.assertNotIn('member',normalize({'delivery':[{'name':'알뜰배달'}]})['delivery'][0])
