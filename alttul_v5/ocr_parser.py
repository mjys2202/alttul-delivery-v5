import re
from io import BytesIO
from PIL import Image,ImageOps

def read_image(raw):
    import pytesseract
    with Image.open(BytesIO(raw)) as im:
        if im.width*im.height>20_000_000:raise ValueError('이미지가 너무 큽니다.')
        im=ImageOps.exif_transpose(im).convert('L'); im.thumbnail((1800,3000))
        return pytesseract.image_to_string(ImageOps.autocontrast(im),lang='kor+eng',config='--psm 6',timeout=25)

def extract(text):
    # Only explicit labels on the same line or the next line. Conflicts remain unknown.
    def find(labels):
        vals=set()
        for line in text.splitlines():
            for label in labels:
                m=re.search(label+r'\s*[:：]?\s*([0-9][0-9,]*)\s*원',line)
                if m: vals.add(int(m.group(1).replace(',','')))
        return next(iter(vals)) if len(vals)==1 else None
    return {'restaurant':next((m.group(1).strip() for m in re.finditer(r'(?m)^\s*(BBQ[^>\n]+?)\s*>',text)), ''),'food_total':find(['메뉴\\s*금액','음식\\s*금액','음식\\s*총\\s*금액','주문\\s*금액']),'final_total':find(['결제\\s*예정\\s*금액','최종\\s*결제\\s*금액']),'coupon_discount':None,'coupon_minimum':None,'coupon_methods':[],'delivery':[], 'notes':['OCR은 취소선과 회원 여부를 확정하지 않습니다. 아래 원문을 확인하고 배달비 및 쿠폰을 직접 입력하세요.']}
