import re
from io import BytesIO
from PIL import Image, ImageOps

MONEY=re.compile(r'(?<!\d)(\d[\d,]*)\s*원')
def read_image(raw):
    import pytesseract
    with Image.open(BytesIO(raw)) as im:
        if im.width*im.height>20_000_000: raise ValueError('이미지가 너무 큽니다.')
        im=ImageOps.exif_transpose(im).convert('RGB'); im.thumbnail((1800,3000))
        data=pytesseract.image_to_data(im,lang='kor+eng',config='--psm 11',output_type=pytesseract.Output.DICT,timeout=30)
        words=[(t.strip(),x,y,w,h) for t,x,y,w,h in zip(data['text'],data['left'],data['top'],data['width'],data['height']) if t.strip()]
        # Preserve spatial layout, grouping words by their vertical centers.
        lines=[]
        for word in sorted(words,key=lambda a:a[2]+a[4]/2):
            cy=word[2]+word[4]/2
            group=next((g for g in lines if abs(g[0][2]+g[0][4]/2-cy)<max(8,word[4]*.55)),None)
            if group is None: lines.append([word])
            else: group.append(word)
        text='\n'.join(' '.join(w[0] for w in sorted(g,key=lambda a:a[1])) for g in lines)
        delivery=[]
        for name in ('한집배달','알뜰배달','가게배달'):
            anchors=[]
            for g in lines:
                ordered=sorted(g,key=lambda a:a[1])
                for j in range(len(ordered)):
                    joined=''
                    for z in ordered[j:j+5]:
                        joined+=z[0].replace(' ','')
                        if joined.startswith(name): anchors.append(ordered[j]); break
                        if not name.startswith(joined): break
            if not anchors: continue
            a=anchors[0]; x,y,w,h=a[1:]; span=im.width*.29
            crop=im.crop((max(0,x-int(im.width*.025)),y,min(im.width,x+int(span)),min(im.height,y+int(im.height*.11))))
            # Separate card text from adjacent columns. Gray crossed-out price is often missed.
            card=pytesseract.image_to_string(ImageOps.autocontrast(crop.convert('L')),lang='kor+eng',config='--psm 6',timeout=15)
            vals=[int(v.replace(',','')) for v in re.findall(r'(?<!\d)(\d[\d,]*)\s*(?:원|운|%|OF)',card)]
            if not vals and re.search(r'(?m)\b0\s*[F원운]?',card): vals=[0]
            # Two vertically ordered prices are candidates, not proof of membership.
            d={'name':name,'available':True,'minimum':None,'regular':None,'member':None,'displayed':None}
            if vals: d['displayed']=vals[-1]
            club_visible=bool(re.search(r'배\s*민\s*클럽\s*할인',text))
            if name=='가게배달' and len(vals)==1:
                d['regular']=d['member']=vals[0]
            elif name!='가게배달' and club_visible and vals:
                d['member']=vals[-1]
                if len(vals)==2 and vals[0]>vals[1]: d['regular']=vals[0]
                if d['regular'] is None:
                    # Retry the faint price row between the time and the bold fee.
                    gray=crop.convert('L')
                    band=gray.crop((0,int(gray.height*.35),int(gray.width*.85),int(gray.height*.72)))
                    band=ImageOps.autocontrast(band.resize((band.width*3,band.height*3)))
                    raw_price=pytesseract.image_to_string(band,lang='eng',config='--psm 6 -c tessedit_char_whitelist=0123456789,',timeout=10)
                    candidates=[int(v.replace(',','')) for v in re.findall(r'\d{1,3},\d{3}|\d{4,5}',raw_price)]
                    candidates=[v for v in candidates if d['member']<v<=50000]
                    if len(set(candidates))==1: d['regular']=candidates[0]
            delivery.append(d)
        if any('픽업' in w[0] for w in words): delivery.append({'name':'픽업','minimum':0,'regular':0,'member':0,'displayed':0})
        return {'text':text,'delivery':delivery}

def extract(text):
    def find(labels):
        vals=set()
        for label in labels:
            for m in re.finditer(label+r'\s*[:：]?\s*([0-9][0-9,]*)\s*(?:원|운|%)',text): vals.add(int(m.group(1).replace(',','')))
        return next(iter(vals)) if len(vals)==1 else None
    restaurant=next((m.group(1).strip() for m in re.finditer(r'(?m)^\s*(BBQ[^\n>›]+?)(?:\s*[>›]|\s+함께주문|$)',text)), '')
    return {'restaurant':restaurant,'food_total':find([r'메뉴\s*금액',r'음식\s*금액',r'음식\s*총\s*금액',r'주문\s*금액']),'final_total':find([r'결\s*제\s*예\s*정\s*금\s*액',r'결제\s*예정\s*금액',r'최종\s*결제\s*금액']),'coupon_discount':None,'coupon_minimum':None,'coupon_methods':[],'delivery':[], 'notes':[]}

def extract_images(images):
    text='\n'.join(i['text'] for i in images); out=extract(text)
    for name in ('한집배달','알뜰배달','가게배달','픽업'):
        rows=[d for i in images for d in i['delivery'] if d['name']==name]
        if not rows: continue
        d={'name':name,'available':True}
        for k in ('minimum','regular','member','displayed'):
            vals={r.get(k) for r in rows if r.get(k) is not None}; d[k]=next(iter(vals)) if len(vals)==1 else None
        # Explicit club discount can reconstruct the original fee for the selected free-delivery card.
        club=re.search(r'배\s*민\s*클럽\s*할인[^\n]*?[-−]\s*([\d,]+)\s*원',text)
        if name=='알뜰배달' and club and d['displayed']==0 and re.search(r'배\s*달\s*팁[^\n]*?0\s*[원운%]',text) and re.search(r'알뜰배달주문하기',re.sub(r'\s+','',text)):
            d['regular']=int(club.group(1).replace(',','')); d['member']=0
        # Infer only the selected card from its explicit discount; never copy it to other cards.
        if name=='픽업': d.update(minimum=0,regular=0,member=0,displayed=0)
        out['delivery'].append(d)
    # Only explicit ordinary coupon labels; never treat club savings as coupons.
    discounts=set(); minimums=set()
    for line in text.splitlines():
        compact=re.sub(r'\s+','',line)
        if '클럽' in compact: continue
        m=re.search(r'(?:일반쿠폰|쿠폰할인|할인쿠폰)[:：-]?(\d[\d,]*)원',compact)
        if m: discounts.add(int(m.group(1).replace(',','')))
        m=re.search(r'(\d[\d,]*)원이상.*쿠폰',compact)
        if m: minimums.add(int(m.group(1).replace(',','')))
    if len(discounts)==1: out['coupon_discount']=discounts.pop()
    if len(minimums)==1: out['coupon_minimum']=minimums.pop()
    out['minimum']=None
    m=re.search(r'최소\s*주문\s*금액\s*[:：]?\s*([\d,]+)\s*원',text)
    if m: out['minimum']=int(m.group(1).replace(',',''))
    out['coupons']=[]
    for line in text.splitlines():
        compact=re.sub(r'\s+','',line)
        if '클럽' in compact: continue
        m=re.search(r'(?:일반쿠폰|쿠폰할인|할인쿠폰)[:：-]?(\d[\d,]*)원',compact)
        if m:
            value=int(m.group(1).replace(',',''))
            c=dict(threshold=out.get('coupon_minimum') if len(discounts)<=1 else None,discount=value,methods=[],stack=False)
            if c not in out['coupons']: out['coupons'].append(c)
    out['notes']=['사진별 정보를 통합했습니다. 같은 주문인지 확인하세요. 배민클럽 표시가 있으면 회원 요금 후보를 자동 입력합니다. 가게배달 단일 요금은 일반·회원 동일로 가정합니다. 모든 후보를 확인하세요. 배민클럽 할인은 일반 쿠폰에 포함하지 않습니다.']
    return out
