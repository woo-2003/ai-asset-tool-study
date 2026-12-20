"""분석 결과 파일을 읽고 쓴다. 숫자는 이 함수가 만든 표에서만 다시 읽는다."""
import sys
from pathlib import Path

import pandas as pd

LIB = Path(__file__).resolve().parent
ROOT = LIB.parents[1]
SCRIPTS = ROOT / "03_데이터" / "scripts"
SURVEY_DIR = ROOT / "02_설문"
for folder in (SCRIPTS, SURVEY_DIR, LIB):
    text = str(folder)
    if text not in sys.path:
        sys.path.insert(0, text)

import config

SURVEY_NOTE = "교육용 합성데이터"
PUBLIC_NOTE = "실제 공개 자료 · 확인일 2026-11-24"
CI_MEMO = "신뢰구간은 Holm 보정하지 않은 개별 구간"
_NOTES = []


def root():
    return Path(config.ROOT)


def out_dir():
    path = root() / "04_분석" / "out"
    path.mkdir(parents=True, exist_ok=True)
    return path


def table_dir():
    path = out_dir() / "tables"
    path.mkdir(parents=True, exist_ok=True)
    return path


def figure_dir():
    path = out_dir() / "figures"
    path.mkdir(parents=True, exist_ok=True)
    return path


def processed_dir():
    return root() / "03_데이터" / "processed"


def add_note(filename, memo):
    _NOTES.append({"파일": filename, "메모": memo})


def write_table(frame, name, public=False, ci_note=False, extra_note=None, data_note=None):
    table = frame.copy()
    if data_note is None:
        note = PUBLIC_NOTE if public else SURVEY_NOTE
    else:
        note = data_note
    table.insert(0, "데이터", note)
    if ci_note:
        add_note(name, CI_MEMO)
    if extra_note:
        add_note(name, extra_note.replace("\n", " "))
    path = table_dir() / name
    table.to_csv(path, index=False, encoding="utf-8-sig", lineterminator="\n")
    return path


def flush_notes():
    path = table_dir() / "_notes.csv"
    frame = pd.DataFrame(_NOTES, columns=["파일", "메모"]).drop_duplicates()
    frame.to_csv(path, index=False, encoding="utf-8-sig", lineterminator="\n")
    return path


def read_table(name):
    path = table_dir() / name
    return pd.read_csv(path, encoding="utf-8-sig")
