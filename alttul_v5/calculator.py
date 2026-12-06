"""Pure integer-won calculations; no AI or UI dependency."""
from dataclasses import dataclass

METHODS = ('한집배달','알뜰배달','가게배달','픽업')
@dataclass(frozen=True)
class Method:
    name: str
    minimum: int
    regular: int
    member: int
    coupon: bool = False

def compare(food, extras, methods, threshold, discount, member):
    if min(food, threshold, discount) < 0: raise ValueError('음수 금액은 허용되지 않습니다.')
    rows=[]
    for name, price in [('추가 없음',0), *extras]:
        if price < 0: raise ValueError('추가 메뉴 가격 오류')
        subtotal=food+price
        for m in methods:
            if min(m.minimum,m.regular,m.member)<0: raise ValueError('배달 조건 오류')
            if subtotal < m.minimum: continue
            fee=m.member if member else m.regular
            saving=min(subtotal,discount) if m.coupon and subtotal>=threshold else 0
            rows.append({'방식':m.name,'추가 메뉴':name,'음식 금액':subtotal,'배달비':fee,'쿠폰':saving,'결제 금액':subtotal+fee-saving})
    return sorted(rows,key=lambda r:r['결제 금액'])

def monthly(regular, member, count, subscription):
    if not regular or not member: return None
    a,b=regular[0]['결제 금액'],member[0]['결제 금액']
    delta=a-b
    return {'미가입':a*count,'가입':b*count+subscription,'절약':delta*count-subscription,'손익분기':(subscription+delta-1)//delta if delta>0 else (0 if subscription==0 and delta==0 else None)}

def compare_multi(food, extras, methods, coupons, member):
    rows=[]
    for name,price in [('추가 없음',0),*extras]:
        subtotal=food+price
        for m in methods:
            if subtotal<m.minimum: continue
            eligible=[c for c in coupons if m.name in c['methods'] and subtotal>=c['threshold']]
            saving=min(subtotal,max([0,sum(c['discount'] for c in eligible if c['stack'])]+[c['discount'] for c in eligible]))
            fee=m.member if member else m.regular
            rows.append({'방식':m.name,'추가 메뉴':name,'음식 금액':subtotal,'배달비':fee,'쿠폰':saving,'결제 금액':subtotal+fee-saving})
    return sorted(rows,key=lambda r:r['결제 금액'])
