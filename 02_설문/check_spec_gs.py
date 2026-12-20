"""spec.py의 질문·보기·격자 행·도움말이 Apps Script 파일에 그대로 있는지 검사한다."""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import spec as S


def collect():
    found = []

    def add(value):
        if isinstance(value, str) and value.strip():
            found.append(value)

    add(S.TITLE)
    add(S.DESCRIPTION)
    add(S.CONSENT_HELP)
    add(S.Q_CONSENT)
    add(S.CONSENT_YES)
    add(S.CONSENT_NO)
    add(S.Q_ELIG)
    add(S.ELIG_YES)
    add(S.ELIG_NO)
    for _code, question, kind, options in S.BASIC:
        add(question)
        if kind == "choice":
            for option in options:
                add(option)
    for title, name, items in S.AREAS:
        add(title)
        add(S.AREA_HELP)
        add(S.imp_title(name))
        add(S.sat_title(name))
        for code, text in items:
            add(S.row_label(code, text))
    for option in S.IMP_COLS + S.SAT_COLS:
        add(option)
    for code, text in S.KANO_FEATURES:
        add(S.row_label(code, text))
    for option in S.KANO_COLS:
        add(option)
    add(S.KANO_HELP)
    add(S.Q_KANO_F)
    add(S.Q_KANO_D)
    add(S.Q_O1)
    for option in S.O1_OPTS:
        add(option)
    add(S.Q_O2)
    add(S.Q_O3)
    add(S.O3_HELP)
    for option in S.INTENT_OPTS:
        add(option)
    add(S.Q_PRIORITY)
    add(S.PRIORITY_HELP)
    add(S.Q_OPT_CONSENT)
    add(S.OPT_YES)
    add(S.OPT_NO)
    add(S.OPT_HELP)
    add(S.Q_GENDER)
    for option in S.GENDER_OPTS:
        add(option)
    add(S.Q_T1)
    add(S.Q_T2)
    add(S.Q_T3)
    add(S.END_TITLE)
    add(S.END_HELP)
    unique = []
    seen = set()
    for text in found:
        if text not in seen:
            seen.add(text)
            unique.append(text)
    return unique


def main():
    gs_path = HERE / "01_설문생성_AppsScript.gs"
    gs = gs_path.read_text(encoding="utf-8")
    gs = gs.replace("\\n", "\n").replace('\\"', '"')
    strings = collect()
    missing = [text for text in strings if text not in gs]
    print(f"검사 문자열 {len(strings)}개 / 누락 {len(missing)}개")
    for text in missing:
        shown = text if len(text) <= 180 else text[:180] + "…"
        print("누락:", shown.replace("\n", "\\n"))
    return 1 if missing else 0


if __name__ == "__main__":
    sys.exit(main())
