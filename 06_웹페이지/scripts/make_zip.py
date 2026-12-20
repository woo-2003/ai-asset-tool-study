"""제출용 빌드 압축 파일을 만든다. 경로는 슬래시로 넣고, 실행 방법을 함께 담는다."""

from __future__ import annotations

import json
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
WEB = ROOT / "06_웹페이지"
DIST = WEB / "dist"
OUT = WEB / "out" / "06_웹페이지_빌드.zip"
SITE = WEB / "content" / "site.json"

GUIDE = """정우영 인공지능 기말과제 웹페이지 실행 방법

1. 가장 쉬운 방법
   https://wy-ai-asset-study.web.app 에 접속합니다. 설치할 것이 없습니다.

2. 이 압축 파일로 내 컴퓨터에서 열기
   이 페이지는 React로 만든 사이트라서 index.html을 두 번 눌러서는 열리지 않습니다. 간단한 웹 서버로 엽니다.
   (1) Node.js 18 이상을 설치합니다.
   (2) 압축을 푼 폴더에서 명령 프롬프트(터미널)를 열고 아래를 입력합니다.
       npx serve -s .
   (3) 화면에 나온 주소(보통 http://localhost:3000)를 브라우저에서 엽니다.
   Python만 있다면 python -m http.server 8000 을 입력하고 http://localhost:8000 에서 시작해 위 메뉴로 이동합니다. 이 방법은 /role 같은 하위 주소에서 새로고침하면 열리지 않습니다.

3. 폴더 구성
   index.html, 404.html: 페이지
   assets: 화면 코드, 스타일, 글꼴
   data: 분석 결과 숫자(results.json), 표, 그림
   og.png, favicon.svg: 링크 미리보기 그림과 아이콘

4. 분석 코드와 데이터
   Python 분석 코드(05 노트북), 설문 응답 시트, 공고와 기사 추적표는 제출 폴더의 다른 파일에 있습니다.
"""


def guide_text() -> str:
    site = json.loads(SITE.read_text(encoding="utf-8"))
    repo = str(site.get("repoUrl") or "").strip()
    text = GUIDE
    if repo:
        text += f"   코드 저장소: {repo}\n"
    return text


def main() -> None:
    if not DIST.is_dir():
        raise SystemExit("dist 폴더가 없습니다. 먼저 npm run build를 실행하세요.")
    OUT.parent.mkdir(parents=True, exist_ok=True)
    if OUT.exists():
        OUT.unlink()
    with zipfile.ZipFile(OUT, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("실행 방법.txt", guide_text().encode("utf-8-sig"))
        for path in sorted(DIST.rglob("*")):
            if path.is_file():
                archive.write(path, path.relative_to(DIST).as_posix())
    print(OUT.relative_to(ROOT).as_posix())


if __name__ == "__main__":
    main()
