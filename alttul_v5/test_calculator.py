import unittest
from calculator import Method,compare,monthly
class Tests(unittest.TestCase):
    def test_cart(self):
        methods=[Method('알뜰배달',18000,4100,0)]
        a=compare(32000,[],methods,0,0,False); b=compare(32000,[],methods,0,0,True)
        self.assertEqual(b[0]['결제 금액'],32000)
        self.assertEqual(monthly(a,b,4,3990)['절약'],12410)
    def test_extra(self):
        r=compare(16000,[('사이드',2000)],[Method('배달',18000,0,0,True)],18000,3000,True)
        self.assertEqual(r[0]['결제 금액'],15000)
    def test_ties(self):
        self.assertEqual(len(compare(10000,[],[Method('A',0,0,0),Method('B',0,0,0)],0,0,False)),2)
    def test_coupon_cap(self):
        self.assertEqual(compare(1000,[],[Method('A',0,500,500,True)],0,2000,False)[0]['결제 금액'],500)
    def test_no_eligible(self):
        self.assertEqual(compare(1000,[],[Method('A',2000,0,0)],0,0,False),[])
    def test_no_savings(self):
        a=compare(1000,[],[Method('A',0,0,0)],0,0,False)
        self.assertEqual(monthly(a,a,4,3990)['절약'],-3990)
if __name__=='__main__': unittest.main()
