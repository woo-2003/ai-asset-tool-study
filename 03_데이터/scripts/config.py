"""경로와 설문 공개 시각.

노트북이나 Colab에서는 import 한 뒤 ROOT만 바꾸면 된다.
경로는 함수로 읽으므로, 첫 호출 전에 ROOT를 덮어쓰면 된다.
"""
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SURVEY_OPEN = datetime(2026, 11, 28, 9, 0)


def survey_spec_dir():
    path = ROOT / "02_설문"
    text = str(path)
    if text not in sys.path:
        sys.path.insert(0, text)
    return path


def raw_dir():
    return ROOT / "03_데이터" / "raw"


def dict_dir():
    return ROOT / "03_데이터" / "dict"


def processed_dir():
    return ROOT / "03_데이터" / "processed"


def corpus_dir():
    return ROOT / "03_데이터" / "corpus"


def survey_xlsx():
    return raw_dir() / "03_설문응답_더미데이터.xlsx"
