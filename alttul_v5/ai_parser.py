import json,re
from calculator import METHODS
PROMPT='''첨부한 배민 장바구니와 결제 화면을 동일 주문인지 확인하고 아래 JSON 형식으로만 출력해 주세요. 주소, 전화번호 등 개인정보는 제외하세요. 보이지 않는 값은 null, 금액은 원 단위 정수. 중복 화면을 합산하지 마세요. 음식 총액은 옵션 포함, 배달비 및 할인 전입니다. 회원 할인 배달비를 일반 쿠폰으로 중복 차감하지 마세요. 취소선만으로 회원 할인이라고 단정하지 마세요. 회원 여부가 불명확한 배달비는 displayed에만 기록하세요. 쿠폰 적용 방식이 불명확하면 coupon_methods는 빈 배열. 픽업이 실제로 표시된 경우에만 minimum, regular, member, displayed를 0으로 설정하세요 (프로그램 가정). 쿠폰은 coupons 배열에 각각 기록하고 중복 가능이 명시된 경우에만 stack을 true로 설정하세요. minimum은 배달 공통 최소 주문금액입니다. 서로 다른 주문이면 notes에 경고하고 합산하지 마세요.
'''+json.dumps({'restaurant':None,'food_total':None,'final_total':None,'coupon_discount':None,'coupon_minimum':None,'coupon_methods':[],'minimum':None,'coupons':[{'threshold':None,'discount':None,'methods':[],'stack':False}],'delivery':[{'name':n,'minimum':None,'regular':None,'member':None,'displayed':None} for n in METHODS],'notes':[]},ensure_ascii=False,indent=2)
def parse_json(raw):
    if len(raw)>50000: raise ValueError('JSON이 너무 깁니다.')
    raw=raw.strip(); raw=re.sub(r'^```(?:json)?\s*|\s*```$','',raw,flags=re.I)
    obj=json.loads(raw)
    if not isinstance(obj,dict): raise ValueError('JSON 객체가 필요합니다.')
    def amount(v):
        if v is None:return None
        if type(v) is not int or not 0<=v<=100000000:raise ValueError('금액은 0 이상의 정수 또는 null이어야 합니다.')
        return v
    out={k:amount(obj.get(k)) for k in ['food_total','final_total','coupon_discount','coupon_minimum']}
    out['restaurant']=str(obj.get('restaurant') or '')[:150]
    out['notes']=[str(x)[:500] for x in obj.get('notes',[])][:20]
    out['coupon_methods']=[n for n in obj.get('coupon_methods',[]) if n in METHODS]
    out['delivery']=[]; seen=set()
    for d in obj.get('delivery',[]):
        n=d.get('name')
        if n not in METHODS or n in seen:raise ValueError('배달 방식 이름 또는 중복 오류')
        seen.add(n); out['delivery'].append({'name':n,**{k:amount(d.get(k)) for k in ['minimum','regular','member','displayed']}})
    out['minimum']=amount(obj.get('minimum'))
    if 'coupons' in obj:
        out['coupons']=[dict(threshold=amount(c.get('threshold')),discount=amount(c.get('discount')),methods=[n for n in c.get('methods',[]) if n in METHODS],stack=c.get('stack') is True) for c in obj['coupons'][:10] if c.get('discount') is not None]
    return out
