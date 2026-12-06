from copy import deepcopy
DEFAULTS={'알뜰배달':0,'한집배달':1000}
def normalize(data):
    data=deepcopy(data)
    for d in data.get('delivery',[]):
        n=d['name']
        if not any(d.get(k) is not None for k in ('minimum','regular','member','displayed')) and not d.get('available'): continue
        if n in DEFAULTS and d.get('member') is None:
            d['member']=DEFAULTS[n]; d['member_source']='기본값'
        if n=='가게배달' and d.get('member') is None:
            d['member']=d.get('regular') if d.get('regular') is not None else d.get('displayed'); d['member_source']='동일 요금 가정'
        if n=='가게배달' and d.get('regular') is None: d['regular']=d.get('displayed')
        if n=='픽업': d.update(minimum=0,regular=0,member=0,member_source='프로그램 가정')
    return data
