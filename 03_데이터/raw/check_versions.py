"""v1·v2·v2.1 더미데이터 응답 값을 검사한다. 파일을 수정하지 않는다.

v1 대 v2: 우선 반영 열만, 비교 전에 v1 칸의 E2·P4 보기 문구를 v2 문구로 바꾼다.
보기 문구는 spec.row_label로 만들고, 아래 확인용 문자열과 다르면 멈춘다.

v2 대 v2.1: 사용 횟수·생성 횟수·걸린 시간 세 열은
v2 숫자를 spec 구간에 넣은 문구가 v2.1 문구와 같은지 315행을 본다.
나머지 열(타임스탬프 포함)은 글자가 같아야 한다.
"""
import csv
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "02_설문"))

import spec as S

V1_PATH = HERE / "_v1" / "03_설문응답_더미데이터.csv"
V2_PATH = HERE / "_v2" / "03_설문응답_더미데이터.csv"
V21_PATH = HERE / "03_설문응답_더미데이터.csv"

# v2 질문 문구. 지금 spec은 v2.1이라 이 세 문장은 여기 적는다.
V2_QUESTIONS = {
    "use_count": "최근 4주 동안 생성 도구를 몇 회 사용하셨습니까? (3회 이상, 숫자만 입력)",
    "gen_attempts": "최근 4주 동안, 마음에 드는 결과 하나를 얻기까지 보통 몇 번 생성하셨습니까? (숫자만 입력)",
    "adopt_min": "최근 4주 동안, 생성을 시작해서 결과를 실제 작업에 쓰기까지 보통 몇 분 걸렸습니까? (숫자만 입력)",
}
BAND_CODES = ("use_count", "gen_attempts", "adopt_min")

# 확인용. 실제 비교에 쓰는 문구는 spec.row_label이 만든다.
CONFIRM = {
    "E2": (
        "E2. 생성 결과를 도구 안에서 바로 옮기고, 크기를 바꾸고, 지울 수 있음",
        "E2. 생성 결과를 도구 안에서 바로 원하는 자리에 배치할 수 있음",
    ),
    "P4": (
        "P4. 저작권·출처 문제를 확인할 수 있음",
        "P4. 생성 결과에 저작권 문제가 없는지 확인할 수 있음",
    ),
}
V1_ITEM_TEXT = {
    "E2": "생성 결과를 도구 안에서 바로 옮기고, 크기를 바꾸고, 지울 수 있음",
    "P4": "저작권·출처 문제를 확인할 수 있음",
}
OLD_GEN = "마음에 드는 결과 하나를 얻기까지 보통 몇 번 생성하십니까? (숫자만 입력)"
OLD_ADOPT = "생성을 시작해서 결과를 실제 작업에 쓰기까지 보통 몇 분 걸립니까? (숫자만 입력)"
OLD_T2 = (
    "그 불편이 어떻게 바뀌면 좋겠습니까? 원하는 기능과, 그렇게 바뀌면 좋아질 점을 적어 주세요. "
    "불편이 없었다면 새로 바라는 기능을 적어도 됩니다. (선택)"
)
CODE_RE = re.compile(r"^([GEPT][1-4])\. ")


def _question(code):
    return next(question for name, question, _kind, _opts in S.BASIC if name == code)


def _labels():
    current = dict(S.ALL_ITEMS)
    built = {}
    for code in ("E2", "P4"):
        old = S.row_label(code, V1_ITEM_TEXT[code])
        new = S.row_label(code, current[code])
        confirm_old, confirm_new = CONFIRM[code]
        if old != confirm_old or new != confirm_new:
            print(f"{code} 보기 문구가 확인용 문자열과 다릅니다.")
            print("  v1 코드:", old)
            print("  v1 확인:", confirm_old)
            print("  v2 코드:", new)
            print("  v2 확인:", confirm_new)
            raise SystemExit(1)
        built[code] = (old, new)
    return built


def _read(path):
    with path.open(encoding="utf-8-sig", newline="") as handle:
        rows = list(csv.reader(handle))
    if not rows:
        raise SystemExit(f"비어 있음: {path}")
    return rows[0], rows[1:]


def _codes(text):
    if text == "":
        return []
    found = []
    for part in text.split(", "):
        match = CODE_RE.match(part)
        found.append(match.group(1) if match else part)
    return found


def _integer(text):
    number = float(text)
    if not number.is_integer():
        raise ValueError(text)
    return int(number)


def compare_v1_v2():
    labels = _labels()
    old_e2, new_e2 = labels["E2"]
    old_p4, new_p4 = labels["P4"]
    swaps = (
        (old_e2, new_e2),
        (old_p4, new_p4),
        (OLD_GEN, V2_QUESTIONS["gen_attempts"]),
        (OLD_ADOPT, V2_QUESTIONS["adopt_min"]),
        (OLD_T2, S.Q_T2),
    )

    def rename(title):
        for old, new in swaps:
            title = title.replace(old, new)
        return title

    v1_header, v1_rows = _read(V1_PATH)
    v2_header, v2_rows = _read(V2_PATH)
    renamed = [rename(title) for title in v1_header]
    recruit_q = _question("recruit_channel")
    priority_q = S.Q_PRIORITY
    v2_only = [title for title in v2_header if title not in renamed]
    v1_only = [title for title in renamed if title not in v2_header]
    failed = False
    if v1_only or v2_only != [recruit_q]:
        failed = True
        print("열 제목이 대응되지 않습니다.")
        print("  v1에만:", v1_only)
        print("  v2에만:", v2_only)

    if len(v1_rows) != 315 or len(v2_rows) != 315:
        failed = True
        print(f"행 수 v1={len(v1_rows)} v2={len(v2_rows)} (기대 315)")

    if priority_q not in v1_header or priority_q not in v2_header:
        print("우선 반영 열이 없습니다.")
        return 1

    v2_index = {title: index for index, title in enumerate(v2_header)}
    compared = 0
    substituted = 0
    priority_diff = 0
    other_diff = 0
    code_mismatch = 0
    samples = []

    if not failed:
        for v1_title, v2_title in zip(v1_header, renamed):
            compared += 1
            left = v1_header.index(v1_title)
            right = v2_index[v2_title]
            for row_number, (old_row, new_row) in enumerate(zip(v1_rows, v2_rows), start=2):
                old_value = old_row[left]
                new_value = new_row[right]
                if v2_title == priority_q:
                    swapped = old_value.replace(old_e2, new_e2).replace(old_p4, new_p4)
                    if swapped != old_value:
                        substituted += 1
                    if swapped != new_value:
                        priority_diff += 1
                        if len(samples) < 8:
                            samples.append((row_number, old_value, new_value))
                    if _codes(swapped) != _codes(new_value):
                        code_mismatch += 1
                elif old_value != new_value:
                    other_diff += 1
                    if len(samples) < 8:
                        samples.append((row_number, f"{v2_title} | {old_value}", new_value))

    different = priority_diff + other_diff
    print(f"v1-v2 비교 열 {compared}개")
    print(f"v1-v2 치환이 적용된 칸 수 {substituted}")
    print(f"v1-v2 다른 칸 {different} (우선 반영 {priority_diff}, 그 외 {other_diff})")
    print(f"v1-v2 우선 반영 항목 코드 불일치 행 수 {code_mismatch}")
    print(f"v1-v2 새 열: {v2_only}")
    for row_number, old_value, new_value in samples:
        print(f"  행 {row_number}")
        print(f"    v1: {old_value}")
        print(f"    v2: {new_value}")
    if failed or different or code_mismatch:
        return different if different else 1
    return 0


def compare_v2_v21():
    v2_header, v2_rows = _read(V2_PATH)
    v21_header, v21_rows = _read(V21_PATH)
    rename = {V2_QUESTIONS[code]: _question(code) for code in BAND_CODES}
    mapped = [rename.get(title, title) for title in v2_header]
    failed = False
    if mapped != v21_header:
        failed = True
        print("v2와 v2.1 열 제목이 세 문항 외에서 다릅니다.")
        print("  v2를 바꾼 머리글:", [title for title in mapped if title not in v21_header])
        print("  v2.1에만:", [title for title in v21_header if title not in mapped])
    if len(v2_rows) != 315 or len(v21_rows) != 315:
        failed = True
        print(f"행 수 v2={len(v2_rows)} v2.1={len(v21_rows)} (기대 315)")
    # 응답 시트는 63열이다. 세 문항을 빼면 60열이다.
    other_columns = [title for title in v21_header if title not in rename.values()]
    if len(v21_header) != 63 or len(other_columns) != 60:
        failed = True
        print(f"전체 열 {len(v21_header)}개, 세 문항을 뺀 열 {len(other_columns)}개 (기대 63열, 나머지 60열)")

    band_rows = 0
    other_diff = 0
    samples = []
    if not failed:
        v2_index = {title: index for index, title in enumerate(v2_header)}
        v21_index = {title: index for index, title in enumerate(v21_header)}
        for row_number, (old_row, new_row) in enumerate(zip(v2_rows, v21_rows), start=2):
            row_bad = False
            for code in BAND_CODES:
                old_text = old_row[v2_index[V2_QUESTIONS[code]]]
                new_text = new_row[v21_index[_question(code)]]
                if old_text == "":
                    expected = ""
                else:
                    try:
                        expected = S.band_label(code, _integer(old_text))
                    except ValueError:
                        expected = None
                if expected != new_text:
                    row_bad = True
                    if len(samples) < 8:
                        samples.append((row_number, code, old_text, expected, new_text))
            if row_bad:
                band_rows += 1
            for title in other_columns:
                if old_row[v2_index[title]] != new_row[v21_index[title]]:
                    other_diff += 1
                    if len(samples) < 8:
                        samples.append((row_number, title, old_row[v2_index[title]], "", new_row[v21_index[title]]))

    print(f"v2-v2.1 세 문항 구간 불일치 행 {band_rows}")
    print(f"v2-v2.1 나머지 열 다른 칸 {other_diff}")
    for row_number, name, old_text, expected, new_text in samples:
        print(f"  행 {row_number} {name}")
        print(f"    v2: {old_text}")
        if expected != "":
            print(f"    구간: {expected}")
        print(f"    v2.1: {new_text}")
    if failed or band_rows or other_diff:
        return 1
    return 0


def main():
    v1_diff = compare_v1_v2()
    v21_status = compare_v2_v21()
    if v1_diff or v21_status:
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
