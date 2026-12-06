from pathlib import Path
import html, json
import streamlit as st
import streamlit.components.v1 as components
from calculator import METHODS, Method, compare, monthly
from ai_parser import PROMPT, parse_json
from ocr_parser import read_image, extract_images
from delivery_defaults import normalize, DEFAULTS

ROOT=Path(__file__).parent
st.set_page_config(page_title='알뜰배달단',page_icon='🛵',layout='centered')
# Persist only input widget values, never transient button states.
_persistent_inputs = ('threshold', 'discount','food','restaurant') + tuple(n+f for n in METHODS for f in ('minimum','regular','member')) + tuple(f'extra_{f}{i}' for i in range(3) for f in ('name','price'))
for _key in _persistent_inputs:
    if _key in st.session_state:
        st.session_state[_key] = st.session_state[_key]
st.markdown('<style>'+ (ROOT/'style.css').read_text()+'</style>',unsafe_allow_html=True)
def won(v): return '확인 필요' if v is None else f'{v:,}원'
def amount(label,key,default=None):
    if key not in st.session_state: st.session_state[key]=default
    return st.number_input(label,min_value=0,max_value=100000000,step=100,key=key,value=None)
def apply(data):
    data=normalize(data)
    s=st.session_state
    s['restaurant']=data.get('restaurant') or ''
    s['auto_loaded']=True
    for k,f in [('food','food_total'),('discount','coupon_discount'),('threshold','coupon_minimum')]: s[k]=data.get(f)
    s['use_coupon']=bool(data.get('coupon_discount'))
    s['selected']=[]
    s['displayed_candidates']={}
    s['member_sources']={}
    s['edit_fees']=False
    s['extra_open']=False
    for n in METHODS:
        for f in ('minimum','regular','member'): s[n+f]=None
    for d in data.get('delivery',[]):
        n=d['name']
        s['displayed_candidates'][n]=d.get('displayed')
        s['member_sources'][n]=d.get('member_source','분석값')
        for f in ('minimum','regular','member'): s[n+f]=d.get(f)
        if n=='픽업' and any(d.get(f) is not None for f in ('minimum','regular','member','displayed')):
            for f in ('minimum','regular','member'): s[n+f]=0
        if any(d.get(f) is not None for f in ('regular','member','displayed')): s['selected'].append(n)
    s['coupon_methods']=data.get('coupon_methods',[])
    for i in range(3): s[f'extra_name{i}']=''; s[f'extra_price{i}']=0
    s['confirmed']=False
    s['applied']=True

def preview(data):
    data=normalize(data)
    st.markdown('#### 분석한 주문 정보')
    if data.get('restaurant'): st.write(data['restaurant'])
    a,b=st.columns(2); a.metric('음식 총액',won(data.get('food_total'))); b.metric('사진 속 결제금액',won(data.get('final_total')))
    for d in data.get('delivery',[]):
        if any(d.get(f) is not None for f in ('regular','member','displayed','minimum')):
            st.write(f"**{d['name']}** · 비회원 {won(d.get('regular'))} / 회원 {won(d.get('member'))}")
            if d.get('member_source'): st.caption('회원 요금: '+d['member_source'])
            if d.get('displayed') is not None: st.caption('사진 표시 요금: '+won(d['displayed']))
    if data.get('coupon_discount') is not None: st.write('일반 쿠폰 할인: '+won(data['coupon_discount'])+' / 최소 적용금액: '+won(data.get('coupon_minimum')))
    for note in data.get('notes',[]): st.caption(note)
    st.caption('사진과 비교해 확인하세요. 불러오면 기존 주문 입력값이 교체됩니다.')
    st.button('주문 정보 불러오기',type='primary',on_click=apply,args=(data,),use_container_width=True)

left,right=st.columns([1,5],vertical_alignment='center')
left.image(str(ROOT/'logo.webp'),use_container_width=True)
right.markdown('<div class="hero"><div class="eyebrow">ALTTUL DELIVERY · TEAM 04</div><h1>알뜰배달단</h1><p>오늘도 똑똑한 한 끼.</p></div>',unsafe_allow_html=True)
st.markdown('## 주문 정보를 가져오세요')
st.caption('편한 방법으로 주문 정보를 입력해 보세요.')
if 'mode' not in st.session_state: st.session_state.mode='직접 입력'
def choose_mode(name):
    st.session_state.mode=name
    st.session_state.auto_loaded=False
    st.session_state.confirmed=False
with st.container(key='mode_cards'):
    for col,(name,desc,icon) in zip(st.columns(3), [('사진 분석','스크린샷으로 간편하게',':material/document_scanner:'),('ChatGPT','AI 분석 결과 가져오기',':material/auto_awesome:'),('직접 입력','원하는 조건으로 설정',':material/edit_square:')]):
        with col:
            st.button(name+'\n\n'+desc,icon=icon,key='mode_'+name,type='primary' if st.session_state.mode==name else 'secondary',on_click=choose_mode,args=(name,),use_container_width=True)
mode=st.session_state.mode
with st.container(border=True):
    if mode=='사진 분석':
        st.markdown('#### 장바구니 사진으로 시작')
        st.caption('주소와 전화번호를 가린 사진을 올려 주세요. 음식 총액과 배달 방식별 요금 후보를 함께 찾습니다.')
        files=st.file_uploader('사진 선택 (최대 4장)',type=['jpg','jpeg','png','webp'],accept_multiple_files=True)
        if st.button('사진 분석하기',type='primary',use_container_width=True):
            st.session_state.pop('ocr_data',None)
            st.session_state.auto_loaded=False
            try:
                if not 1<=len(files)<=4 or sum(f.size for f in files)>20*1024*1024: raise ValueError('사진 1~4장, 총 20MB 이하로 선택하세요.')
                with st.spinner('사진을 읽고 있어요…'): images=[read_image(f.getvalue()) for f in files]
                st.session_state.ocr_text='\n'.join(i['text'] for i in images); st.session_state.ocr_data=normalize(extract_images(images)); apply(st.session_state.ocr_data)
            except Exception as e: st.error(f'사진을 읽지 못했습니다: {e}. ChatGPT 또는 직접 입력을 이용하세요.')
        if 'ocr_data' in st.session_state:
            preview(st.session_state.ocr_data)
            with st.expander('인식한 글자 확인'): st.text(st.session_state.ocr_text)
    elif mode=='ChatGPT':
        st.markdown('#### AI로 주문 정보 가져오기')
        st.caption('별도 API 비용 없이 이용하세요. ChatGPT 사용량 제한은 적용됩니다.')
        st.write('**1. 분석 요청문 복사**')
        # Copy occurs inside a user-clicked browser component. Download is a fallback.
        payload=json.dumps(PROMPT,ensure_ascii=False).replace('<','\\u003c')
        components.html('''<button id="copy" style="width:100%;padding:12px;background:#fff;color:#244f80;border:1px solid #b8c9db;border-radius:12px;font:600 15px sans-serif;cursor:pointer">분석 요청문 복사</button><script>const promptText='''+payload+''';document.getElementById('copy').onclick=async function(){try{await navigator.clipboard.writeText(promptText);this.textContent='복사 완료!'}catch(e){const t=document.createElement('textarea');t.value=promptText;document.body.appendChild(t);t.select();const ok=document.execCommand('copy');t.remove();this.textContent=ok?'복사 완료!':'아래 요청문 다운로드를 이용하세요';}};</script>''',height=55)
        st.download_button('복사가 안 되면 요청문 다운로드',PROMPT,file_name='분석요청문.txt',mime='text/plain',use_container_width=True)
        st.write('**2. ChatGPT에서 사진 분석**')
        st.caption('개인정보를 가린 사진과 복사한 요청문을 함께 보내세요.')
        st.link_button('ChatGPT 열기 ↗','https://chatgpt.com/',use_container_width=True)
        st.write('**3. 분석 결과 가져오기**')
        raw=st.text_area('ChatGPT 답변',placeholder='답변을 복사해 여기에 붙여넣으세요.',height=100,label_visibility='collapsed')
        if st.button('분석 결과 확인',type='primary',use_container_width=True):
            st.session_state.pop('chat_data',None)
            st.session_state.auto_loaded=False
            try: st.session_state.chat_data=normalize(parse_json(raw)); apply(st.session_state.chat_data)
            except Exception: st.error('답변을 읽지 못했어요. ChatGPT가 생성한 전체 답변을 다시 복사해 주세요.')
        if 'chat_data' in st.session_state: preview(st.session_state.chat_data)
    else: st.caption('아래에 주문 정보를 직접 입력하면 바로 비교할 수 있어요.')
if mode!='직접 입력' and not st.session_state.get('auto_loaded',False):
    st.stop()
if st.session_state.pop('applied',False): st.success('주문 정보를 불러왔어요. 빈칸만 확인해 주세요.')
with st.container(border=True):
    st.markdown('## 01 · 주문 정보' if mode=='직접 입력' else '## 01 · 분석 정보 확인')
    if mode!='직접 입력' and st.session_state.get('food') is not None:
        st.metric('음식 총금액',won(st.session_state.food))
        with st.expander('분석된 주문 정보 수정'):
            st.text_input('음식점 이름 (선택)',key='restaurant')
            food=amount('음식 총금액 (옵션 포함)', 'food')
    else:
        st.text_input('음식점 이름 (선택)',key='restaurant',placeholder='예: BBQ 원주흥업점')
        food=amount('음식 총금액 (옵션 포함)', 'food')
    member=st.toggle('현재 멤버십 회원',key='is_member')
with st.container(border=True):
    st.markdown('## 02 · 배달 방식')
    st.caption('가능한 방식만 선택하세요. 무료인 경우에만 0원을 입력하세요.')
    if 'selected' not in st.session_state: st.session_state.selected=[]
    def toggle_method(n):
        selected=list(st.session_state.selected)
        if n in selected: selected.remove(n)
        else: selected.append(n)
        st.session_state.selected=selected
        st.session_state.confirmed=False
    edit_fees=mode=='직접 입력' or st.toggle('배달비 직접 수정',key='edit_fees')
    methods=[]; missing=[]
    cards=[('알뜰배달','경제적인 묶음 배달',':material/pedal_bike:'),('한집배달','우리 집까지 바로 배달',':material/bolt:'),('가게배달','음식점에서 직접 배달',':material/storefront:'),('픽업','매장에서 직접 수령',':material/shopping_bag:')]
    for start in (0,2):
        for col,(n,desc,icon) in zip(st.columns(2),cards[start:start+2]):
            with col:
                active=n in st.session_state.selected
                with st.container(border=True,key='delivery_'+str(cards.index((n,desc,icon)))):
                    st.button(n+'\n\n'+desc+(' · 선택됨' if active else ' · 선택하기'),icon=icon,key='pick_'+n,type='primary' if active else 'secondary',on_click=toggle_method,args=(n,),use_container_width=True)
                    if active:
                        if n=='픽업':
                            minimum=regular=mem=0
                            st.caption('최소 주문금액 및 배달비 0원 (프로그램 가정)')
                        else:
                            minimum=amount('최소 주문금액',n+'minimum')
                            if edit_fees or st.session_state.get(n+'regular') is None:
                                regular=amount('일반 배달비',n+'regular')
                            else:
                                regular=st.session_state[n+'regular']; st.metric('일반 배달비',won(regular))
                            if n+'member' not in st.session_state or (st.session_state[n+'member'] is None and n in DEFAULTS):
                                if n in DEFAULTS: st.session_state[n+'member']=DEFAULTS[n]
                                elif n=='가게배달' and regular is not None: st.session_state[n+'member']=regular
                            if edit_fees or st.session_state.get(n+'member') is None:
                                mem=amount('멤버십 배달비',n+'member')
                            else:
                                mem=st.session_state[n+'member']; st.metric('멤버십 배달비',won(mem))
                            st.caption('회원 요금 기본값: 알뜰 0원 · 한집 1,000원. 실제 요금에 맞게 수정 가능.')
                        if None in (minimum,regular,mem):
                            missing.append(n); st.caption('빈 금액을 확인해 주세요.')
                            candidate=st.session_state.get('displayed_candidates',{}).get(n)
                            if candidate is not None: st.caption('사진에서 읽은 표시 요금: '+won(candidate))
                        else:
                            methods.append((n,minimum,regular,mem))
                            if regular>mem: st.markdown(f'<div class="saving">멤버십 {regular-mem:,}원 절약</div>',unsafe_allow_html=True)
                    else: st.caption('선택하여 비교에 추가')
    st.caption(f'{len(st.session_state.selected)}가지 주문 방식 선택됨')
def flip(key):
    st.session_state[key]=not st.session_state.get(key,False)
    st.session_state.confirmed=False

def toggle_coupon_method(n):
    chosen=list(st.session_state.get('coupon_methods',[]))
    if n in chosen: chosen.remove(n)
    else: chosen.append(n)
    st.session_state.coupon_methods=chosen
    st.session_state.confirmed=False

with st.container(key='discount_section'):
    st.markdown('## 03 · 할인과 추가 메뉴')
    st.caption('더 저렴하게 주문할 수 있는 조건을 찾아보세요.')
    use_coupon=st.session_state.get('use_coupon',False)
    threshold=discount=0; coupon_methods=[]
    with st.container(border=True,key='coupon_card'):
        st.button('쿠폰 할인 · '+('사용 중' if use_coupon else '추가하기'),icon=':material/local_offer:',key='action_v72_coupon',type='primary' if use_coupon else 'secondary',on_click=flip,args=('use_coupon',),use_container_width=True)
        st.caption('사용 가능한 할인 쿠폰이 있나요?')
        if use_coupon:
            a,b=st.columns(2)
            with a: threshold=amount('최소 적용금액 (원)','threshold')
            with b: discount=amount('할인금액 (원)','discount')
            st.markdown('**쿠폰 적용 가능 방식**')
            for start in (0,2):
                for col,n in zip(st.columns(2),METHODS[start:start+2]):
                    with col:
                        active=n in st.session_state.get('coupon_methods',[])
                        st.button(n,icon=':material/check_circle:' if active else ':material/add_circle:',key='action_v72_coupon_pick_'+n,type='primary' if active else 'secondary',on_click=toggle_coupon_method,args=(n,),use_container_width=True)
            coupon_methods=st.session_state.get('coupon_methods',[])
            st.caption('이미 배달비에 반영된 회원 할인은 제외하세요.')
    extras=[]
    extra_open=st.session_state.get('extra_open',False)
    with st.container(border=True,key='extra_card'):
        st.button('추가 메뉴 비교 · '+('사용 중' if extra_open else '추가하기'),icon=':material/shopping_basket:',key='action_v72_extra',type='primary' if extra_open else 'secondary',on_click=flip,args=('extra_open',),use_container_width=True)
        st.caption('음식을 추가하면 오히려 저렴해질까요?')
        if extra_open:
            st.caption('후보 중 한 개만 추가하는 경우를 각각 비교합니다.')
            for i in range(3):
                a,b=st.columns([2,1])
                with a: name=st.text_input(f'메뉴 {i+1}',key=f'extra_name{i}',placeholder='예: 치즈볼')
                with b: price=amount(f'가격 {i+1} (원)',f'extra_price{i}',0)
                if name.strip() and price: extras.append((name,price))
with st.container(key='membership_section'):
    st.markdown('## 04 · 멤버십 경제성')
    with st.container(border=True,key='membership_card'):
        st.markdown('### 멤버십, 가입하는 게 이득일까요?')
        st.caption('한 달 예상 지출을 비교해 보세요.')
        subscription=amount('월 구독료 (원)','subscription',3990)
        count=st.slider('한 달 예상 주문 횟수',0,30,4,key='monthly_count')
        if st.checkbox('월 30회 초과 주문',key='more_orders'):
            count=st.number_input('월 예상 주문 횟수',31,1000,31,key='custom_count')
        st.markdown(f'<div class="pattern"><small>나의 예상 주문 패턴</small><strong>월 {count}회 · 구독료 {won(subscription)}</strong></div>',unsafe_allow_html=True)
        st.caption('구독료는 예시 기본값입니다. 실제 구독료를 확인하세요.')
confirmed=st.checkbox('입력한 배달비와 최소 주문금액, 할인 조건을 확인했어요.',key='confirmed')
if st.button('최저가 비교하기',icon=':material/calculate:',key='compare_final',type='primary',use_container_width=True):
    if not confirmed or not methods or missing or food is None or food<=0 or None in (threshold,discount,subscription) or (use_coupon and not coupon_methods):
        st.warning('음식 금액, 선택한 배달 방식의 빈칸, 할인 조건 및 확인 체크를 확인해 주세요.')
    else:
        ms=[Method(n,a,b,c,n in coupon_methods) for n,a,b,c in methods]
        reg=compare(food,extras,ms,threshold,discount,False); mem=compare(food,extras,ms,threshold,discount,True); rows=mem if member else reg
        if not rows: st.warning('최소 주문금액을 충족하는 주문이 없어요.')
        else:
            best=rows[0]['결제 금액']; names=' · '.join(r['방식']+' / '+r['추가 메뉴'] for r in rows if r['결제 금액']==best)
            st.markdown(f'<div class="result"><p>가장 합리적인 주문</p><strong>{won(best)}</strong><p>{html.escape(names)}</p></div>',unsafe_allow_html=True)
            with st.container(border=True):
                st.markdown('### 주문 방식별 비교')
                for r in rows:
                    a,b=st.columns([3,1]); a.write(f"**{r['방식']}** · {r['추가 메뉴']}"); b.write(won(r['결제 금액']))
                with st.expander('상세 계산 내역'): st.dataframe(rows,hide_index=True,use_container_width=True)
            m=monthly(reg,mem,count,subscription)
            if m:
                with st.container(border=True):
                    st.markdown('### 한 달 지출 비교')
                    a,b=st.columns(2); a.metric('미가입',won(m['미가입'])); b.metric('가입',won(m['가입']))
                    st.metric('가입 시 절약액' if m['절약']>=0 else '가입 시 추가 지출',won(abs(m['절약'])))
                    st.write('손익분기 주문 횟수:',m['손익분기'] if m['손익분기'] is not None else '없음')
                    st.caption('동일한 주문 반복 및 각 회원 상태별 최저가 기준입니다.')
st.caption('ALTTUL DELIVERY · TEAM 04 | 배민 공식 연동 서비스가 아닙니다. 실제 결제금액을 확인하세요.')
