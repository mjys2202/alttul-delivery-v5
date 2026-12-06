import re
from io import BytesIO
from PIL import Image, ImageOps

NAMES=('한집배달','알뜰배달','가게배달','픽업')
MONEY=re.compile(r'(?<!\d)(\d{1,3}(?:,\d{3})+|\d+)\s*원')
def compact(s): return re.sub(r'\s+','',s)
def amounts(s): return [int(x.replace(',','')) for x in MONEY.findall(s)]
def unique(values):
    v=set(values); return next(iter(v)) if len(v)==1 else None

def read_image(raw):
    import pytesseract
    with Image.open(BytesIO(raw)) as source:
        if source.width*source.height>20_000_000: raise ValueError('이미지가 너무 큽니다.')
        im=ImageOps.exif_transpose(source).convert('RGB'); im.thumbnail((1800,3000))
    data=pytesseract.image_to_data(im,lang='kor+eng',config='--psm 11',output_type=pytesseract.Output.DICT,timeout=30)
    words=[(t.strip(),x,y,w,h) for t,x,y,w,h in zip(data['text'],data['left'],data['top'],data['width'],data['height']) if t.strip()]
    lines=[]
    for word in sorted(words,key=lambda a:a[2]+a[4]/2):
        cy=word[2]+word[4]/2
        group=next((g for g in lines if abs(g[0][2]+g[0][4]/2-cy)<max(8,word[4]*.55)),None)
        if group is None: lines.append([word])
        else: group.append(word)
    lines=[sorted(g,key=lambda a:a[1]) for g in lines]
    text='\n'.join(' '.join(w[0] for w in g) for g in lines)
    delivery=[]
    # Only card headers, not bottom order buttons.
    anchors=[]
    for g in lines:
        for j,w in enumerate(g):
            joined=compact(''.join(z[0] for z in g[j:j+4]))
            for name in NAMES[:3]:
                if joined.startswith(name) and '주문하기' not in joined and w[2]<im.height*.75:
                    anchors.append((name,w)); break
    for name in NAMES[:3]:
        hits=[w for n,w in anchors if n==name]
        if not hits: continue
        x,y,w,h=hits[0]; right=min([a[1] for n,a in anchors if a[1]>x+im.width*.12 and abs(a[2]-y)<im.height*.04]+[x+int(im.width*.31),im.width])
        crop=im.crop((max(0,x-int(im.width*.025)),y,right,min(im.height,y+int(im.height*.115))))
        gray=ImageOps.autocontrast(crop.convert('L'))
        card=pytesseract.image_to_string(gray,lang='kor+eng',config='--psm 6',timeout=15)
        vals=amounts(compact(card)); regular=None
        if name=='가게배달' and len(set(vals))==1: regular=vals[0]
        elif len(vals)>=2 and vals[0]>vals[-1]: regular=vals[0]
        delivery.append(dict(name=name,available=True,regular=regular,displayed=vals[-1] if vals else None,minimum=None,member=None))
    if '픽업' in compact(text): delivery.append(dict(name='픽업',available=True,regular=0,member=0,minimum=0,displayed=0))
    return dict(text=text,delivery=delivery)

def extract(text):
    rows=[compact(l) for l in text.splitlines()]
    def find(labels):
        vals=[]
        for line in rows:
            for label in labels:
                m=re.search(label+r'[:：]?(\d[\d,]*)원',line)
                if m: vals.append(int(m.group(1).replace(',','')))
        return unique(vals)
    restaurant=next((m.group(1).strip() for m in re.finditer(r'(?m)^\s*(BBQ[^\n>›]+?)(?:\s*[>›]|\s+함께주문|$)',text)), '')
    return dict(restaurant=restaurant,food_total=find(['메뉴금액']),final_total=find(['결제예정금액']),minimum=find(['최소주문금액']),coupon_discount=None,coupon_minimum=None,coupon_methods=[],delivery=[],coupons=[],notes=[])

def extract_images(images):
    parsed=[extract(i['text']) for i in images]
    out=extract(''); notes=[]
    for key in ('food_total','final_total','minimum'):
        vals=[p[key] for p in parsed if p[key] is not None]; out[key]=unique(vals)
        if len(set(vals))>1: notes.append(key+' 값이 사진마다 다릅니다. 직접 확인하세요.')
    out['restaurant']=unique([p['restaurant'] for p in parsed if p['restaurant']]) or ''
    for name in NAMES:
        rows=[d for i in images for d in i['delivery'] if d['name']==name]
        if not rows: continue
        d=dict(name=name,available=True,minimum=None,member=None)
        for key in ('regular','displayed'): d[key]=unique([r[key] for r in rows if r.get(key) is not None])
        if name=='픽업': d.update(regular=0,member=0,minimum=0,displayed=0)
        out['delivery'].append(d)
    for i in images:
        text=compact(i['text']); club=re.search(r'배민클럽할인[-−]?(\d[\d,]*)원',text)
        if club and '알뜰배달주문하기' in text and re.search(r'배달팁(?:자세히)?(?:\d[\d,]*원)?0원',text):
            for d in out['delivery']:
                if d['name']=='알뜰배달' and d['regular'] is None: d['regular']=int(club.group(1).replace(',',''))
        for line in i['text'].splitlines():
            s=compact(line)
            if '클럽' in s: continue
            m=re.search(r'(?:일반쿠폰|쿠폰할인|할인쿠폰)[:：-]?(\d[\d,]*)원',s)
            if m:
                c=dict(threshold=None,discount=int(m.group(1).replace(',','')),methods=[],stack=False)
                if c not in out['coupons']: out['coupons'].append(c)
    if out['food_total'] is None: notes.append('메뉴 금액을 찾지 못했습니다. 결제금액 확인 화면을 올리거나 직접 입력하세요.')
    if out['minimum'] is None: notes.append('최소 주문금액은 직접 확인하세요.')
    notes.append('음식 총액은 메뉴 금액만 사용합니다. 하단 주문 버튼 금액과 개별 메뉴 가격은 제외합니다. 결제예정금액은 확인용이며 배민클럽 할인은 중복 차감하지 않습니다.')
    out['notes']=notes
    return out
