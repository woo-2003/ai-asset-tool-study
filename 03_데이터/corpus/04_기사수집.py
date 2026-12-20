"""넥슨 AI 기사 본문 수집 (Colab에서 실행)

- articles.csv 의 URL을 하나씩 열어 본문만 뽑아 articles/ 폴더에 저장한다.
- 본문은 수업 분석용으로만 쓰고, 웹페이지·제출물에는 단어 빈도 같은 집계 결과만 넣는다.
- 뽑힌 본문이 이상하면(광고·메뉴가 섞임, 너무 짧음) 원문을 열어 직접 확인하고 수정한다.

사용법 (Colab):
    !pip -q install trafilatura
    !python 04_기사수집.py
"""
import csv
import os
import time

import requests
import trafilatura

os.makedirs("articles", exist_ok=True)
HEADERS = {"User-Agent": "Mozilla/5.0 (course project; contact: student)"}

rows = list(csv.DictReader(open("articles.csv", encoding="utf-8-sig")))
log = []
for r in rows:
    path = f"articles/{r['id']}.txt"
    try:
        html = requests.get(r["URL"], headers=HEADERS, timeout=20).text
        text = trafilatura.extract(html, include_comments=False, include_tables=False) or ""
        meta = trafilatura.extract_metadata(html)
        date = meta.date if meta and meta.date else ""
    except Exception as e:  # 네트워크 오류 등
        text, date = "", ""
        print(r["id"], "실패:", e)
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)
    log.append({"id": r["id"], "글자 수": len(text), "추출 날짜": date, "목록 날짜": r["날짜"]})
    print(r["id"], len(text), date)
    time.sleep(1.5)  # 서버에 부담을 주지 않도록 천천히

with open("articles/_수집기록.csv", "w", newline="", encoding="utf-8-sig") as f:
    w = csv.DictWriter(f, fieldnames=log[0].keys())
    w.writeheader()
    w.writerows(log)
print("완료. 글자 수가 300자 미만인 기사는 원문을 직접 확인하세요.")
