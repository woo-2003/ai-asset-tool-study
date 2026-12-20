"""기사 본문 조각이 결과 파일에 들어갔는지 확인한다. 조각 내용은 출력하지 않는다."""
import re
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ARTICLE_DIR = ROOT / "03_데이터" / "corpus" / "articles"
PROCESSED = ROOT / "03_데이터" / "processed"
OUT = ROOT / "04_분석" / "out"
NOTEBOOKS = [
    ROOT / "04_분석" / "05_기말과제_AI생성도구_통계분석_상관_TF.ipynb",
    ROOT / "04_분석" / "05b_공고기사_텍스트분석.ipynb",
]
CODE_FILES = [
    ROOT / "04_분석" / "lib" / "text_analysis.py",
    ROOT / "04_분석" / "lib" / "figures.py",
    ROOT / "04_분석" / "lib" / "survey_analysis.py",
]
SPLIT_RE = re.compile(r"[.?!。？！\n]+")
SKIP_NAMES = {"review_removed_lines.csv"}


def fragments():
    found = set()
    for path in sorted(ARTICLE_DIR.glob("*.txt")):
        text = path.read_text(encoding="utf-8-sig")
        for piece in SPLIT_RE.split(text):
            piece = piece.strip()
            if len(piece) >= 20:
                found.add(piece)
    return found


def file_text(path):
    if path.name in SKIP_NAMES:
        return ""
    if path.suffix.lower() == ".xlsx":
        parts = []
        with zipfile.ZipFile(path) as book:
            for name in book.namelist():
                if name.endswith(".xml"):
                    parts.append(book.read(name).decode("utf-8", errors="ignore"))
        return "\n".join(parts)
    return path.read_text(encoding="utf-8-sig", errors="ignore")


def search_targets():
    paths = []
    for path in sorted(PROCESSED.iterdir()):
        if path.is_file() and path.name not in SKIP_NAMES:
            paths.append(path)
    for path in sorted(OUT.rglob("*")):
        if path.is_file() and path.suffix.lower() in {".csv", ".json"}:
            paths.append(path)
    paths.extend(NOTEBOOKS)
    paths.extend(CODE_FILES)
    return paths


def main():
    pieces = fragments()
    hits = []
    for path in search_targets():
        text = file_text(path)
        count = sum(1 for piece in pieces if piece in text)
        if count:
            hits.append((path.relative_to(ROOT).as_posix(), count))
    print(f"검사 조각 {len(pieces)}")
    if not hits:
        print("적중 0")
        return 0
    for name, count in hits:
        print(f"{name} {count}")
    return 1


if __name__ == "__main__":
    sys.exit(main())
