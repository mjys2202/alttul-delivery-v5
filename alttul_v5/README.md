# 알뜰배달단 V5
네이비 카드형 UI, 무료 Tesseract OCR, ChatGPT 답변 가져오기, 직접 입력. API 키 불필요.

## 배포
ZIP 내부 파일을 GitHub 저장소 최상위에 업로드. `.streamlit/config.toml`도 포함해야 테마가 적용됩니다. 숨김 폴더가 보이지 않으면 GitHub에서 직접 해당 경로의 파일을 생성하세요. Streamlit Community Cloud에서 main / app.py / Python 3.12 선택. Secrets 비워 두기. packages.txt는 한국어 OCR 시스템 패키지 설치용입니다.

## 사용
사진 분석은 음식 총액과 결제금액 후보만 추출합니다. ChatGPT는 요청문 복사(실패 시 다운로드), 사진과 요청문 전송, 답변 붙여넣기, 결과 확인, 주문 정보 불러오기 순서입니다. 사진의 개인정보를 가리세요. 미확인 값은 빈칸이며 직접 확인해야 합니다. 일반 쿠폰이 없으면 토글을 끄세요. 추가 메뉴는 후보 중 한 개씩 비교합니다. 회원/비회원 각각의 최저가를 월 주문 횟수에 곱하고 가입 쪽에 구독료를 더합니다. 동일 주문 반복 가정입니다.

## 로컬 실행
`pip install -r requirements.txt` 후 Tesseract 및 kor/eng 언어팩 설치, `streamlit run app.py`. 테스트: `python -m unittest discover -v`.

V4 계산 및 파서 모듈 유지. 실제 배민 연동 없음. OCR 정확도 및 클라우드 실행은 별도 검증 필요. 로고: ChatGPT(OpenAI) 활용 제작.
