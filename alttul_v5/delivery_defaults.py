from copy import deepcopy
DEFAULTS={'알뜰배달':0,'한집배달':1000,'픽업':0}
REGULAR={'알뜰배달':4100,'한집배달':5100,'가게배달':3600,'픽업':0}
def normalize(data):
    data=deepcopy(data)
    mins={d['minimum'] for d in data.get('delivery',[]) if d.get('minimum') is not None and d['name']!='픽업'}
    data['minimum']=data.get('minimum') if data.get('minimum') is not None else next(iter(mins)) if len(mins)==1 else None
    data['delivery']=[d for d in data.get('delivery',[]) if d.get('available') or any(d.get(k) is not None for k in ('minimum','regular','member','displayed'))]
    for d in data['delivery']:
        n=d['name']; fallback=d.get('regular') is None
        d['regular']=REGULAR[n] if fallback else d['regular']
        d['member']=DEFAULTS.get(n,d['regular']); d['member_source']='프로그램 기본값'
        if fallback: d['member_source']+=' / 일반 요금도 예시 기본값'
        if n=='픽업': d.update(minimum=0,regular=0,member=0)
    if 'coupons' not in data:
        data['coupons']=[dict(threshold=data.get('coupon_minimum'),discount=data['coupon_discount'],methods=data.get('coupon_methods',[]),stack=False)] if data.get('coupon_discount') is not None else []
    return data
