# 인공지능 기말과제

넥슨코리아 AI본부 웹 프론트엔드 엔지니어(인턴) 지원을 가정한 인공지능 기말과제입니다. 게임 제작용 AI 생성 도구의 개선 요구를 설문(교육용 합성데이터)과 공고, 기사 텍스트로 분석하고, 부분 재생성 기능을 웹 시제품으로 만든 과정입니다.

## 링크

- 저장소: https://github.com/woo-2003/ai-asset-tool-study
- 사이트: https://wy-ai-asset-study.web.app
- 시제품: https://wy-ai-asset-study.web.app/prototype
- 설문(최종판 v2.1) 응답자 링크: https://docs.google.com/forms/d/e/1FAIpQLSf2Zd99cAnaQDqMrW8YFVTQ2UrovBxIYxDetnlK2uCaj0L37Q/viewform
- Colab 노트북: https://colab.research.google.com/drive/1SflQyqsH6l_hjoaMw5NkCisPqcdHxER_
- 제출 드라이브 폴더: https://drive.google.com/drive/folders/12qLmT_GMzlgo97X_x5omZX225lSGQisa

## 사이트 구성

- 첫 페이지(사례 연구): https://wy-ai-asset-study.web.app/
- 지원 직무: https://wy-ai-asset-study.web.app/role
- 분석: https://wy-ai-asset-study.web.app/analysis
- 기능과 검증: https://wy-ai-asset-study.web.app/design
- 자료와 방법: https://wy-ai-asset-study.web.app/method
- 시제품: https://wy-ai-asset-study.web.app/prototype

## 자료의 성격

- 설문 응답은 실제 응답이 아닌 교육용 합성데이터입니다(시드 20261124). 차이가 있는 항목과 없는 항목을 미리 정해 두고 만들었습니다.
- 공고, 기사, 넥슨 IR 자료는 실제 공개 자료입니다.

## 폴더 구조

- `01_기획서`: 기획서(PDF, Word)는 제출 드라이브 폴더의 01 기획서 파일에 있습니다.
- `02_설문`: 설문 문항 정의와 폼 생성 코드입니다.
- `03_데이터`: 교육용 합성데이터, 공고와 기사 목록, 공고 명사 목록, 전처리 결과입니다.
- `04_분석`: 설문과 공고, 기사 분석 노트북과 결과 표, 그림입니다.
- `05_프로토타입`: 시제품 이벤트 형식과 지표 계산 코드입니다.
- `06_웹페이지`: 포트폴리오 사이트와 부분 재생성 시제품입니다.
- `07_제출`: 공고와 기사 추적표입니다.

Cursor에 준 작업 지시서와 설문 편집 링크는 공개하지 않았습니다.

## 기술

React 19, TypeScript, Vite, Zustand, react-router-dom, HTML Canvas, lucide-react, Playwright와 axe 점검, Firebase Hosting, Python(pandas, scipy, statsmodels, kiwipiepy)

## 다시 실행하기

### Colab

1. 노트북을 엽니다.
2. 모두 실행합니다.
3. 처음 한 번은 세션을 다시 시작합니다.

### 로컬 Python

1. Python 3.11을 씁니다.
2. 패키지 확인: `python -m pip install -r requirements.txt --dry-run`
3. 전처리: `python 03_데이터/scripts/survey_clean.py`
4. 전처리 확인: `python 03_데이터/scripts/check_preprocess.py`
5. 설문 분석: `python 04_분석/lib/survey_analysis.py`
6. 분석 확인: `python 04_분석/check_analysis.py`

기사 본문은 저장소에 없습니다. 그래서 기사 단어 분석을 다시 하려면 먼저 `03_데이터/corpus/04_기사수집.py`로 본문을 모아야 합니다. 이 준비 단계에서는 기사 본문 없이 `04_분석/lib/text_analysis.py`와 `04_분석/lib/results_json.py`를 끝까지 실행하지 못했습니다.

### 웹

`06_웹페이지`에서 실행합니다.

- `npm ci`
- `npm run dev`
- `npm run build`
- `npm test`
- `npm run check-content`
- `npm run check:pages`

### 제출용 압축

`06_웹페이지`에서 `python scripts/make_zip.py`를 실행합니다. 빌드 폴더와 실행 방법.txt를 담습니다.

## 기사 본문

기사 본문을 올리지 않은 이유는 저작권 때문입니다. 기사 목록(`articles.csv`)과 수집 코드(`04_기사수집.py`)로 다시 모을 수 있습니다. 결과에는 집계만 둡니다.

공고 원문도 회사가 쓴 글이라 올리지 않았습니다. 공고 주소는 `03_데이터/corpus/posting_links.csv`에, 분석에 쓴 명사 목록은 `03_데이터/processed/corpus_postings_tokens.csv`에 있습니다.

## AI 활용

- Claude: 기획, 지시서 작성, 결과 대조, 배포 화면 확인
- Cursor: 지시서대로 코드 작성과 실행
- Figma AI 이미지 생성: 시제품 캐릭터 원화 3장(`06_웹페이지/public/prototype/`). 기존 게임 캐릭터 그림을 입력으로 쓰지 않았습니다
- 날짜별 기록과 본인 수행 범위는 사이트의 자료와 방법 페이지(`/method`) AI 활용 기록에 있습니다.

## 연락처

wyjung411@gmail.com
