"""Colab 단독 노트북과 공고·기사 노트북을 만든다.

분석 칸의 함수는 저장소 파일을 실행 시점에 그대로 넣는다.
노트북 파일 안에는 이 컴퓨터의 경로를 적지 않는다.
"""
import base64
from pathlib import Path

import nbformat
from nbformat.v4 import new_code_cell, new_markdown_cell, new_notebook

ROOT = Path(__file__).resolve().parents[1]

SOURCE_FILES = {
    "spec": ROOT / "02_설문" / "spec.py",
    "stats_tools": ROOT / "04_분석" / "lib" / "stats_tools.py",
    "figures": ROOT / "04_분석" / "lib" / "figures.py",
    "survey_clean": ROOT / "03_데이터" / "scripts" / "survey_clean.py",
    "text_clean": ROOT / "03_데이터" / "scripts" / "text_clean.py",
    "survey_analysis": ROOT / "04_분석" / "lib" / "survey_analysis.py",
    "text_analysis": ROOT / "04_분석" / "lib" / "text_analysis.py",
    "simulate": ROOT / "04_분석" / "lib" / "simulate.py",
}
DICT_FILES = (
    "synonyms.csv",
    "compounds.csv",
    "user_words.csv",
    "stopwords.csv",
)
EXTRA_FILES = {
    "item_short_names.csv": ROOT / "04_분석" / "item_short_names.csv",
    "item_keywords.csv": ROOT / "04_분석" / "item_keywords.csv",
    "12_sim_summary.csv": ROOT / "04_분석" / "out" / "tables" / "12_sim_summary.csv",
    "12_h4_extension.csv": ROOT / "04_분석" / "out" / "tables" / "12_h4_extension.csv",
}


def _b64(path):
    return base64.b64encode(path.read_bytes()).decode("ascii")


def _blob_dict(pairs):
    lines = ["{"]
    for key, payload in pairs:
        lines.append(f"    {key!r}: {payload!r},")
    lines.append("}")
    return "\n".join(lines)


def _section(title, curious, method, how):
    return new_markdown_cell(
        f"## {title}\n\n"
        f"**궁금한 것** {curious}\n\n"
        f"**방법** {method}\n\n"
        f"**읽는 법** {how}\n"
    )


def _prepare_source():
    sources = [(name, _b64(path)) for name, path in SOURCE_FILES.items()]
    dicts = [
        (name, _b64(ROOT / "03_데이터" / "dict" / name))
        for name in DICT_FILES
    ]
    extras = [(name, _b64(path)) for name, path in EXTRA_FILES.items()]
    return f"""SOURCES = {_blob_dict(sources)}

DICTS = {_blob_dict(dicts)}

EXTRAS = {_blob_dict(extras)}
"""


PREPARE_CODE = r'''
import os
import sys
import types
from datetime import datetime
from pathlib import Path

import pandas as pd
from IPython.display import Image, display

RESULTS = {}
FIGURES = {}
_PENDING = []

'''


def _prepare_tail():
    return r'''
def install_modules():
    work = Path.cwd()
    lib = work / "lib"
    dictionaries = work / "dict"
    lib.mkdir(exist_ok=True)
    dictionaries.mkdir(exist_ok=True)
    for name in ("stats_tools.py", "figures.py", "survey_analysis.py", "text_analysis.py", "simulate.py"):
        (lib / name).write_text((work / name).read_text(encoding="utf-8"), encoding="utf-8")
    for name in ("synonyms.csv", "compounds.csv", "user_words.csv", "stopwords.csv"):
        (dictionaries / name).write_text((work / name).read_text(encoding="utf-8"), encoding="utf-8")

    config = types.ModuleType("config")
    config.SURVEY_OPEN = datetime(2026, 11, 28, 9, 0)
    config.dict_dir = lambda: dictionaries
    config.survey_spec_dir = lambda: work
    config.raw_dir = lambda: work / "raw"
    config.corpus_dir = lambda: work / "corpus"
    config.ROOT = work

    def processed_dir():
        path = work / "processed"
        path.mkdir(parents=True, exist_ok=True)
        return path

    config.processed_dir = processed_dir
    config.survey_xlsx = lambda: work / "survey.xlsx"
    sys.modules["config"] = config

    def load(name, filename):
        module = types.ModuleType(name)
        module.__file__ = str(filename)
        module.__name__ = name
        sys.modules[name] = module
        code = Path(filename).read_text(encoding="utf-8")
        exec(compile(code, str(filename), "exec"), module.__dict__)
        return module

    load("spec", work / "spec.py")
    load("stats_tools", work / "lib" / "stats_tools.py")

    common = types.ModuleType("common")
    common.__file__ = str(work / "lib" / "common.py")
    notes = []

    def root():
        return work

    def out_dir():
        path = Path(os.environ.get("NOTEBOOK_OUT", str(work / "out")))
        path.mkdir(parents=True, exist_ok=True)
        return path

    def table_dir():
        return out_dir()

    def figure_dir():
        path = out_dir() / "figures"
        path.mkdir(parents=True, exist_ok=True)
        return path

    def add_note(filename, memo):
        notes.append({"파일": filename, "메모": memo})

    def write_table(frame, name, public=False, ci_note=False, extra_note=None, data_note=None):
        table = frame.copy()
        if data_note is None:
            note = common.PUBLIC_NOTE if public else common.SURVEY_NOTE
        else:
            note = data_note
        table.insert(0, "데이터", note)
        if ci_note:
            add_note(name, "신뢰구간은 Holm 보정하지 않은 개별 구간")
        if extra_note:
            add_note(name, extra_note.replace("\n", " "))
        RESULTS[name] = table
        table.to_csv(table_dir() / name, index=False, encoding="utf-8-sig", lineterminator="\n")
        return table

    def flush_notes():
        frame = pd.DataFrame(notes, columns=["파일", "메모"]).drop_duplicates()
        frame.to_csv(table_dir() / "_notes.csv", index=False, encoding="utf-8-sig", lineterminator="\n")
        return frame

    common.SURVEY_NOTE = "교육용 합성데이터"
    common.PUBLIC_NOTE = "실제 공개 자료 · 확인일 2026-11-24"
    common.root = root
    common.out_dir = out_dir
    common.table_dir = table_dir
    common.figure_dir = figure_dir
    common.processed_dir = processed_dir
    common.add_note = add_note
    common.write_table = write_table
    common.flush_notes = flush_notes
    common.read_table = lambda name: RESULTS[name]
    sys.modules["common"] = common

    load("figures", work / "lib" / "figures.py")
    load("survey_clean", work / "survey_clean.py")
    load("text_clean", work / "text_clean.py")
    load("survey_analysis", work / "lib" / "survey_analysis.py")
    load("text_analysis", work / "lib" / "text_analysis.py")
    load("simulate", work / "lib" / "simulate.py")

    figures = sys.modules["figures"]
    original = figures.save_fig

    def save_fig(fig, name, kind="survey", **kwargs):
        path = original(fig, name, kind, **kwargs)
        FIGURES[name] = str(path)
        _PENDING.append(str(path))
        return path

    figures.save_fig = save_fig
    return work


install_modules()
spec = sys.modules["spec"]
survey_clean = sys.modules["survey_clean"]
text_clean = sys.modules["text_clean"]
survey_analysis = sys.modules["survey_analysis"]
text_analysis = sys.modules["text_analysis"]
simulate = sys.modules["simulate"]
print("분석 도구 준비 완료. 설문 버전:", spec.SURVEY_VERSION)


def show_pending():
    for path in _PENDING:
        display(Image(filename=path))
    _PENDING.clear()


def format_number(value):
    if pd.isna(value):
        return ""
    text = f"{float(value):.2f}"
    if text == "-0.00":
        return "0.00"
    return text


def format_p(value):
    if pd.isna(value):
        return ""
    if float(value) < 0.001:
        return "<.001"
    return f"{float(value):.3f}"


def _is_p(column):
    name = str(column)
    return name in {"p", "Holm p", "p_holm"} or "p값" in name or name.endswith(" p")


def _is_count(column):
    name = str(column)
    if _is_p(name):
        return False
    exact = {
        "유효 n", "유효_n", "n", "인원", "빈도", "순위", "TF", "언급자_수",
        "valid", "blank", "none", "뺀 수", "충족수", "그룹당", "유효 응답 수",
    }
    return name in exact or name.endswith("행 수")


def show_table(frame):
    shown = frame.copy()
    for column in shown.columns:
        if _is_p(column):
            shown[column] = [format_p(value) for value in frame[column]]
        elif _is_count(column):
            shown[column] = ["" if pd.isna(value) else str(int(value)) for value in frame[column]]
        elif pd.api.types.is_float_dtype(frame[column]):
            shown[column] = [format_number(value) for value in frame[column]]
    with pd.option_context(
        "display.max_rows", max(len(shown), 1),
        "display.max_columns", max(shown.shape[1], 1),
        "display.width", 10000,
        "display.max_colwidth", None,
    ):
        display(shown)
'''


INTRO = """# AI 이미지·에셋 도구 설문 — 통계 분석

교육용 합성데이터입니다. 실제 사람의 응답이 아닙니다. 원본 315행에서 제외 규칙을 적용하면 분석 행은 300행입니다. 만족도는 최근 4주 동안 쓰던 도구에 대한 점수이고, O3(새 도구 써 볼 의향)는 소개문에 나온 새 도구에 대한 점수입니다.

## 처음 실행하기

위에서부터 순서대로 실행합니다. 기본은 제출 폴더의 03 구글 시트를 읽습니다. 시트 이름은 `설문지 응답 시트1`을 먼저 고르고, 그 이름이 없으면 열이 63개인 시트를 고릅니다. 엑셀 파일을 직접 올리려면 불러오기 칸에서 `INPUT_MODE`를 `"upload"`로 바꿉니다. 채점용 문제행 목록이 있어도 행을 빼는 데는 쓰지 않습니다. 비교가 필요할 때만 선택 칸을 켭니다.

Colab에서 처음 실행하면 [1] 칸이 패키지를 설치하고 빨간 SystemExit와 함께 멈춥니다. 의도한 멈춤이며, 세션을 다시 시작한 뒤 모두 실행하면 끝까지 실행됩니다(약 2분).

## 이 노트북의 분석

| 분석 | 확인할 질문 | 사용하는 자료 |
| --- | --- | --- |
| 응답자 구성 | 누가 답했고 몇 행이 남았나 | 배경 문항, 제외 기록 |
| 점수 분포 | 중요도·만족도가 어디에 몰렸나 | 16항목 중요도·만족도 |
| 대응표본 t (H1) | 중요도가 만족도보다 큰가 | 16쌍, Holm |
| IPA | 평균 기준과 3점 기준에서 사분면이 달라지나 | 중요도·만족도 평균 |
| 집단 차이 (H2~H6) | 미리 정한 점수 종류가 집단마다 다른가 | Welch, Games–Howell, Holm 5 |
| Kano | 기능이 있으면 좋은가, 없으면 안 되나 | K1~K4 |
| 만족도 상관 | 만족도 16문항은 같이 움직이는가 | 고유 120쌍, 순열검정, Holm |
| 종합문항 상관 | 지금 도구 문항과 새 도구 문항은 같은 뜻인가 | O1·O2·O3, 별도 Holm |
| 행동 (H7·H8) | 만족도가 낮으면 채택이 늦나, 그 차이가 새 도구 의향과 같이 가나 | Spearman, HC3 |
| 우선 선택 | 무엇을 먼저 고치라고 골랐나 | 복수선택, 분모는 이 문항 유효 응답자 |
| 서술형 TF | 어떤 단어가 반복되나 | T1·T2·T3, 워드클라우드는 보조 |
| 기능 후보 | 기획서 네 규칙 중 몇 개를 채우나 | 차이, Kano, 선택률 |
| 분석 확인 | 심어 둔 차이를 찾으려면 몇 명이 필요한가 | 저장된 반복 결과, A/B 표본수 계산 |

## 숫자 표시

화면의 평균·표준편차·신뢰구간·통계량·상관·비율은 소수 2자리, 인원과 횟수는 정수, p는 0.001 미만이면 `<.001`, 그 외에는 소수 3자리입니다. 저장된 표와 내려받는 CSV는 반올림하지 않습니다. 유의 여부는 반올림하지 않은 Holm p가 0.05보다 작은지로 판단합니다.

## 저장된 출력

이 파일에 보이는 표와 그림은 로컬 파이썬 실행 결과입니다. Colab에서 칸을 다시 실행하면 그 실행 결과로 바뀝니다.

## 분석 범위

설문 응답만 다룹니다. 채용 공고와 기사 단어는 별도 노트북에 있습니다. 반복 시뮬레이션은 저장된 결과를 보여주고, 그 칸의 `RUN_SIM`이 True일 때만 다시 계산합니다. 1000회는 오래 걸립니다.
"""

LOAD_CODE = r'''
import io
import os
import re

import pandas as pd

INPUT_MODE = "sheet"
SHEET_URL = "https://docs.google.com/spreadsheets/d/1GJy6GWue6ax-__5cfAL4z-yhzMomDPt5XQEksfS9Hng/edit?usp=sharing"


def _read_book():
    local = os.environ.get("LOCAL_INPUT", "").strip()
    if local:
        return pd.read_excel(local, sheet_name=None, engine="openpyxl")
    if INPUT_MODE == "sheet":
        matched = re.search(r"/d/([a-zA-Z0-9-_]+)", SHEET_URL)
        if not matched:
            raise ValueError("구글 시트 링크에서 파일 id를 찾지 못했습니다.")
        url = f"https://docs.google.com/spreadsheets/d/{matched.group(1)}/export?format=xlsx"
        return pd.read_excel(url, sheet_name=None, engine="openpyxl")
    from google.colab import files
    uploaded = files.upload()
    name = next(iter(uploaded))
    return pd.read_excel(io.BytesIO(uploaded[name]), sheet_name=None, engine="openpyxl")


def pick_sheet(book):
    if "설문지 응답 시트1" in book:
        return book["설문지 응답 시트1"]
    for frame in book.values():
        if frame.shape[1] == 63:
            return frame
    raise ValueError("열이 63개인 시트를 찾지 못했습니다.")


raw_book = _read_book()
raw = pick_sheet(raw_book)
expected = list(survey_clean.column_map(spec))
unknown = [name for name in raw.columns if name not in expected]
missing = [name for name in expected if name not in raw.columns]
print(f"열 {raw.shape[1]}개, 행 {len(raw)}개, 이름을 못 붙인 열 {len(unknown)}개, 없는 제목 {len(missing)}개")
if unknown or missing or raw.shape[1] != 63:
    raise ValueError("헤더가 설문 정의와 맞지 않습니다.")
print("헤더가 설문 정의 63개와 일치합니다.")
'''

PREPROCESS_CODE = r'''
built = survey_clean.build_survey(raw)
stats = built["stats"]
full = built["full"]
for frame in (stats, full):
    for name in frame.columns:
        if isinstance(frame[name].dtype, pd.CategoricalDtype):
            frame[name] = frame[name].astype("object")
log = pd.DataFrame(built["log_rows"])
synonym_pairs, compound_pairs, user_words, stopwords = text_clean.load_dictionaries()
kiwi = text_clean._make_kiwi(user_words)
free_text = text_clean.build_free_text(full, kiwi, stopwords, synonym_pairs, compound_pairs)
steps = ["원본 로드", "동의 안 함", "조건 미충족", "테스트 응답", "중복 제출"]
exclusion_preview = log[log["단계"].isin(steps)].set_index("단계").loc[steps].reset_index()
show_table(exclusion_preview)
print(
    f"원본 {int(exclusion_preview.iloc[0]['처리 전 행 수'])}행, "
    f"제외 후 {int(exclusion_preview.iloc[-1]['처리 후 행 수'])}행"
)
for _, row in exclusion_preview.iterrows():
    if row["뺀 수"]:
        print(f"{row['단계']}: {int(row['뺀 수'])}행")

COMPARE_PROBLEM = False
if COMPARE_PROBLEM:
    from google.colab import files
    problem_upload = files.upload()
    problem_name = next(iter(problem_upload))
    problem = pd.read_csv(io.BytesIO(problem_upload[problem_name]))
    print("문제행 목록", len(problem), "행. 비교만 하고 분석 행에서는 빼지 않습니다.")
else:
    print("문제행 목록은 전처리에 쓰지 않습니다. 비교가 필요할 때만 COMPARE_PROBLEM을 True로 바꿉니다.")
'''

RESPONDENT_CODE = r'''
# [표 먼저]
people = survey_analysis.step_respondents(stats, log)
show_table(people["exclusion"])
show_table(people["people"])
show_table(people["bands"])
print(people["sentence"])
# [그래프 다음]
show_pending()
'''

DIST_CODE = r'''
# [표 먼저]
dist = survey_analysis.step_distribution(stats)
show_table(dist["desc"])
print(dist["sentence"])
# [그래프 다음]
show_pending()
'''

H1_CODE = r'''
# [표 먼저]
h1 = survey_analysis.step_h1(stats)
show_table(h1["table"])
print(h1["sentence"])
ipa = survey_analysis.step_ipa(dist["desc"])
show_table(ipa["table"])
print(ipa["sentence"])
# [그래프 다음]
show_pending()
'''

GROUP_CODE = r'''
# [표 먼저]
groups = survey_analysis.step_groups(stats)
show_table(groups["table"])
if len(groups["pairs"]):
    show_table(groups["pairs"])
print(groups["sentence"])
# [그래프 다음]
show_pending()
'''

KANO_CODE = r'''
# [표 먼저]
kano = survey_analysis.step_kano(stats)
show_table(kano["table"])
show_table(kano["by_team"])
print(kano["sentence"])
# [그래프 다음]
show_pending()
'''

CORR_CODE = r'''
# [표 먼저]
import numpy as np

corr = survey_analysis.step_corr_satisfaction(stats)
codes = [code for code, _text in spec.ALL_ITEMS]
labels = [f"{code} {survey_analysis._short_name(code)}" for code in codes]
matrix = pd.DataFrame(np.eye(len(codes)), index=labels, columns=labels)
for _, row in corr["table"].iterrows():
    left = f"{row['문항 A']} {row['짧은 이름 A']}"
    right = f"{row['문항 B']} {row['짧은 이름 B']}"
    matrix.loc[left, right] = row["ρ"]
    matrix.loc[right, left] = row["ρ"]
show_table(matrix.reset_index().rename(columns={"index": "문항"}))
significant = corr["table"].loc[corr["table"]["유의"] == "예"].sort_values("ρ", ascending=False)
show_table(significant[[
    "문항 A", "문항 B", "짧은 이름 A", "짧은 이름 B", "유효 n", "ρ", "p", "Holm p",
]])
print(corr["sentence"])
print("전체 쌍은 09_corr_satisfaction.csv")
print("더미데이터를 만들 때 응답자마다 만족도를 전반적으로 높게 또는 낮게 주는 성향을 넣었으므로, 만족도 문항끼리 약한 양의 상관이 생기는 것은 예상된 결과이다.")
# [그래프 다음]
show_pending()
'''

OUTCOME_CODE = r'''
# [표 먼저]
outcomes = survey_analysis.step_corr_outcomes(stats)
show_table(outcomes["table"])
print(outcomes["sentence"])
print("O1과 O2는 지금 쓰는 도구이고 O3은 새 도구이다. 상관이 있어도 지금 도구 의향으로 새 도구 수요를 대신 판단할 수 없다.")
# [그래프 다음]
show_pending()
'''

BEHAVIOR_CODE = r'''
# [표 먼저]
behavior = survey_analysis.step_h7_h8(stats)
show_table(behavior["h7"])
show_table(behavior["coef"])
show_table(behavior["test"])
show_table(behavior["holm"])
print(behavior["sentence"])
# [그래프 다음]
show_pending()
'''

PRIORITY_CODE = r'''
# [표 먼저]
priority = survey_analysis.step_priority(stats, free_text, h1["table"], kano["table"])
show_table(priority["rates"])
show_table(priority["by_role"])
print(priority["sentence"])
print("선택률의 분모는 이 문항의 유효 응답자 수이다.")
# [그래프 다음]
show_pending()
'''

TF_CODE = r'''
# [표 먼저]
free = text_analysis.step_free_text(free_text)
for frame in free["questions"]:
    show_table(frame)
role_frame = RESULTS["10_tf_role.csv"]
roles = survey_analysis._options("role")
for question in ("T1", "T2", "T3"):
    part = role_frame[role_frame["문항"] == question]
    words = list(dict.fromkeys(part["단어"]))
    view = pd.DataFrame({"단어": words})
    counts = []
    for role in roles:
        role_part = part[part["역할"] == role].set_index("단어")
        view[role] = [float(role_part.loc[word, "천개당_빈도"]) for word in words]
        counts.append(f"{role} valid {int(role_part['valid'].iloc[0])}")
    print(f"{question} 1,000단어당 빈도 ({', '.join(counts)})")
    show_table(view)
print("전체 역할 표는 10_tf_role.csv")
print(free["sentence"])
print("가상 응답 예시 열은 문장 은행에서 고른 예이다.")
# [그래프 다음]
show_pending()
'''

CANDIDATE_CODE = r'''
# [표 먼저]
show_table(priority["priority"])
leaders = priority["priority"].loc[priority["priority"]["후보"] == "후보"].copy()
print(priority["sentence"])
if len(leaders):
    best = leaders.iloc[0]
    print(
        f"정렬 첫 후보는 {best['항목']}이고 충족수는 {int(best['충족수'])}이다. "
        "같은 충족수에서는 평균 차이가 큰 항목이 앞이다."
    )
print(priority["memo"])
'''

CHECK_CODE = r'''
RUN_SIM = False
N_SIM = 1000


def sim_rate_table(frame):
    order = list(dict.fromkeys(frame["검정"]))
    wide = frame.pivot(index="검정", columns="n", values="확인율").reindex(order)
    wide.columns = [int(name) for name in wide.columns]
    wide = wide.reindex(columns=sorted(wide.columns))
    expect = frame.drop_duplicates("검정").set_index("검정").reindex(order)["기대"]
    wide.insert(0, "기대(있음/없음)", expect.to_numpy())
    return wide.reset_index()


summary = pd.read_csv("12_sim_summary.csv", encoding="utf-8-sig")
extension = pd.read_csv("12_h4_extension.csv", encoding="utf-8-sig")
print("저장된 결과: 로컬 실행, N_SIM=1000")
show_table(sim_rate_table(summary))
print("전체 표는 12_sim_summary.csv")
print("기대가 '없음'인 검정의 확인율은 1 − 거짓양성률이다.")
show_table(extension)
if RUN_SIM:
    print(f"이번 실행: N_SIM={N_SIM}, 저장된 결과와 같은 숫자는 N_SIM=1000일 때만")
    fresh = simulate.run_simulation(n_sim=N_SIM)
    show_table(sim_rate_table(fresh["summary"]))
    print("기대가 '없음'인 검정의 확인율은 1 − 거짓양성률이다.")
sizes = simulate.sample_size()
show_table(sizes["table"])
print(f"A/B 그룹당 {sizes['per_group']}명, 군집 보정 {sizes['clustered']}")
'''

ZIP_CODE = r'''
import json
import zipfile
from pathlib import Path

settings = {
    "seed": 20261124,
    "permutation_resamples": 9999,
    "holm": "Holm",
    "n_sim_stored": 1000,
    "run_sim": False,
    "survey_version": spec.SURVEY_VERSION,
    "data_note": "교육용 합성데이터",
    "per_group": int(sizes["per_group"]),
    "n_clean": int(len(stats)),
    "n_pairs": int(len(corr["table"])),
    "n_holm_sig": int((corr["table"]["유의"] == "예").sum()),
}
drop_names = {"text_raw", "text_clean", "tokens", "tokens_sl"}
archive_path = Path(os.environ.get("NOTEBOOK_OUT", ".")) / "analysis_results.zip"
with zipfile.ZipFile(archive_path, "w", zipfile.ZIP_DEFLATED) as archive:
    for name, frame in RESULTS.items():
        drop = [column for column in frame.columns if column in drop_names or "예시" in str(column)]
        archive.writestr(name, frame.drop(columns=drop).to_csv(index=False))
    for name, path in FIGURES.items():
        archive.write(path, arcname=f"figures/{name}.png")
    archive.writestr("settings.json", json.dumps(settings, ensure_ascii=False, indent=2))
print(f"ZIP 항목 {len(RESULTS) + len(FIGURES) + 1}개")
'''

DOCS = """## 공식 문서

- [scipy.stats.ttest_rel](https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats.ttest_rel.html)
- [scipy.stats.ttest_ind (equal_var=False)](https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats.ttest_ind.html)
- [scipy.stats.spearmanr](https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats.spearmanr.html)
- [scipy.stats.permutation_test](https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats.permutation_test.html)
- [statsmodels.stats.oneway.anova_oneway (use_var=unequal)](https://www.statsmodels.org/stable/generated/statsmodels.stats.oneway.anova_oneway.html)
- [statsmodels.stats.multitest.multipletests (method=holm)](https://www.statsmodels.org/stable/generated/statsmodels.stats.multitest.multipletests.html)
- [statsmodels OLS HC3](https://www.statsmodels.org/stable/generated/statsmodels.regression.linear_model.OLSResults.get_robustcov_results.html)
- [kiwipiepy](https://github.com/bab2min/kiwipiepy)
"""

INSTALL_CODE = r'''
import importlib.metadata as metadata
import subprocess
import sys

ip = get_ipython()
if ip is not None and not getattr(ip, "_title_magic_ready", False):
    _run_cell = ip.run_cell

    def _run_cell_after_title(raw_cell, *args, **kwargs):
        lines = raw_cell.splitlines()
        if lines and lines[0].startswith("#@title"):
            rest = lines[1:]
            if rest and rest[0].startswith("%%"):
                raw_cell = "\n".join(rest)
        return _run_cell(raw_cell, *args, **kwargs)

    ip.run_cell = _run_cell_after_title
    ip._title_magic_ready = True

pins = {
    "pandas": "3.1.1",
    "numpy": "2.4.6",
    "matplotlib": "3.11.2",
    "scipy": "1.17.1",
    "statsmodels": "0.15.0",
    "kiwipiepy": "0.25.1",
    "kiwipiepy_model": "0.25.0",
    "openpyxl": "3.1.5",
    "koreanize-matplotlib": "0.1.1",
    "wordcloud": "1.9.4",
    "networkx": "3.6.1",
}
restart_names = {"pandas", "numpy", "scipy", "statsmodels"}
to_install = []
restart = []
for name, version in pins.items():
    try:
        current = metadata.version(name)
    except metadata.PackageNotFoundError:
        current = None
    print(f"{name} 설치됨 {current}, 기준 {version}")
    if current != version:
        to_install.append(f"{name}=={version}")
        if name in restart_names:
            restart.append(name)
try:
    bottleneck_now = metadata.version("bottleneck")
except metadata.PackageNotFoundError:
    bottleneck_now = None
print(f"bottleneck 설치됨 {bottleneck_now if bottleneck_now else '설치 안 됨'}")


def _older_than(current, minimum):
    if current is None:
        return True
    current_parts = tuple(int(part) for part in str(current).split(".")[:3])
    minimum_parts = tuple(int(part) for part in minimum.split(".")[:3])
    return current_parts < minimum_parts


if _older_than(bottleneck_now, "1.5.0"):
    to_install.append("bottleneck>=1.5.0")
    restart.append("bottleneck")
if to_install:
    subprocess.check_call([sys.executable, "-m", "pip", "install", "-q", *to_install])
if restart:
    print(
        "패키지 버전을 맞췄습니다. 메뉴 [런타임 → 세션 다시 시작]을 누른 뒤 "
        "[런타임 → 모두 실행]을 다시 누르세요. 두 번째 실행에서는 이 칸이 멈추지 않습니다."
    )
    raise SystemExit
import koreanize_matplotlib
print("패키지 준비 완료")
'''


def _writefile_cell(filename, path, write_name=None):
    text = path.read_text(encoding="utf-8")
    if not text.endswith("\n"):
        text += "\n"
    target = write_name or filename
    source = (
        f"#@title {filename} — 원본 그대로 복사 (수정하지 않아도 됩니다)\n"
        f"%%writefile {target}\n"
        f"{text}"
    )
    return new_code_cell(source)


def _copied_files():
    return [
        ("spec.py", ROOT / "02_설문" / "spec.py"),
        ("stats_tools.py", ROOT / "04_분석" / "lib" / "stats_tools.py"),
        ("figures.py", ROOT / "04_분석" / "lib" / "figures.py"),
        ("survey_clean.py", ROOT / "03_데이터" / "scripts" / "survey_clean.py"),
        ("text_clean.py", ROOT / "03_데이터" / "scripts" / "text_clean.py"),
        ("survey_analysis.py", ROOT / "04_분석" / "lib" / "survey_analysis.py"),
        ("text_analysis.py", ROOT / "04_분석" / "lib" / "text_analysis.py"),
        ("simulate.py", ROOT / "04_분석" / "lib" / "simulate.py"),
        ("synonyms.csv", ROOT / "03_데이터" / "dict" / "synonyms.csv"),
        ("compounds.csv", ROOT / "03_데이터" / "dict" / "compounds.csv"),
        ("user_words.csv", ROOT / "03_데이터" / "dict" / "user_words.csv"),
        ("stopwords.csv", ROOT / "03_데이터" / "dict" / "stopwords.csv"),
        ("item_short_names.csv", ROOT / "04_분석" / "item_short_names.csv"),
        ("item_keywords.csv", ROOT / "04_분석" / "item_keywords.csv"),
        ("12_sim_summary.csv", ROOT / "04_분석" / "out" / "tables" / "12_sim_summary.csv"),
        ("12_h4_extension.csv", ROOT / "04_분석" / "out" / "tables" / "12_h4_extension.csv"),
    ]


def _section_one():
    lines = [
        "## [1] 분석 도구 준비",
        "",
        "**궁금한 것** 이 노트북만으로 설문 분석을 다시 계산할 수 있는가.",
        "",
        "**방법** 아래 칸은 분석 파이프라인과 같은 코드이다. 파일을 글자 그대로 복사해 두었고, 압축하거나 인코딩하지 않았다. 칸을 수정하지 않아도 된다.",
        "",
        "**읽는 법** 각 칸 제목이 파일 이름이다. 설문 버전이 출력되면 준비된 것이다.",
        "",
        "| 칸 제목 | 내용 |",
        "| --- | --- |",
        "| spec.py | 설문 문항 정의 |",
        "| stats_tools.py | 검정·Holm·순열 상관 |",
        "| figures.py | 그림 저장과 한글 글꼴 |",
        "| survey_clean.py | 응답 열 이름과 제외 규칙 |",
        "| text_clean.py | 서술형 토큰 |",
        "| survey_analysis.py | 설문 통계와 그림 |",
        "| text_analysis.py | 서술형 단어 빈도 |",
        "| simulate.py | 반복 시뮬레이션과 A/B 표본수 |",
        "| 02_더미데이터_생성.py | 더미데이터를 만든 코드다. 반복 시뮬레이션(RUN_SIM)만 이 코드를 쓴다. |",
        "| synonyms.csv 외 사전 | 표기 통일·불용어·복합어 |",
        "| item_short_names.csv, item_keywords.csv | 짧은 이름과 대표 문장 키워드 |",
        "| 12_sim_summary.csv, 12_h4_extension.csv | 저장된 반복 결과 |",
        "",
    ]
    return new_markdown_cell("\n".join(lines))


def build_colab():
    cells = [
        new_markdown_cell(INTRO),
        _section_one(),
        new_code_cell(INSTALL_CODE),
    ]
    for name, path in _copied_files():
        cells.append(_writefile_cell(name, path))
        if name == "simulate.py":
            cells.append(new_code_cell(
                "from pathlib import Path\n"
                "Path('03_데이터/raw').mkdir(parents=True, exist_ok=True)\n"
            ))
            cells.append(new_markdown_cell(
                "더미데이터를 만든 코드다. 반복 시뮬레이션(RUN_SIM)만 이 코드를 쓴다."
            ))
            cells.append(_writefile_cell(
                "02_더미데이터_생성.py",
                ROOT / "03_데이터" / "raw" / "02_더미데이터_생성.py",
                write_name="03_데이터/raw/02_더미데이터_생성.py",
            ))
    cells.extend([
        new_code_cell(PREPARE_CODE + _prepare_tail()),
        _section(
            "[2] 응답 파일 불러오기와 열 확인",
            "올린 파일이 설문 63열인가.",
            "기본은 제출 폴더의 03 구글 시트이다. 엑셀을 직접 올리려면 `INPUT_MODE`를 `upload`로 바꾼다. `LOCAL_INPUT`이 있으면 그 파일을 읽는다.",
            "열 63개와 없는 제목 0개이면 다음 칸으로 간다.",
        ),
        new_code_cell(LOAD_CODE),
        _section(
            "[3] 분석 설정과 자동 전처리",
            "315행에서 무엇이 빠지고 300행이 남았나.",
            "동의, 참여 조건, 테스트 시각, 5분 이내 중복의 마지막만 남긴다. 빈칸은 평균으로 채우지 않는다.",
            "단계별 남은 행을 본다. 문제행 목록은 비교용이며 행을 빼지 않는다.",
        ),
        new_code_cell(PREPROCESS_CODE),
        _section(
            "[4] 응답자 구성",
            "분석에 남은 사람은 역할·경력·팀·도구가 어떻게 나뉘나. 행동 문항은 어느 구간에 몰리나.",
            "범주는 인원과 비율, 행동 세 문항은 구간 빈도와 누적 50%가 되는 중앙 구간이다.",
            "비율의 분모는 그 문항의 유효 응답이다.",
        ),
        new_code_cell(RESPONDENT_CODE),
        _section(
            "[5] 중요도·만족도 점수 분포",
            "16개 항목의 점수는 어느 쪽에 몰려 있나.",
            "항목마다 중요도와 만족도의 평균, 표준편차, 1~5점과 판단 어려움 비율을 낸다.",
            "막대가 가려지지 않게 보기 이름은 그림 아래에 둔다.",
        ),
        new_code_cell(DIST_CODE),
        _section(
            "[6] 중요도와 만족도 차이(H1)",
            "중요도가 만족도보다 큰 항목은 어디인가. IPA 기준선을 전체 평균에서 3점으로 바꾸면 사분면이 달라지나.",
            "대응표본 t, Cohen dz, 95% 신뢰구간. 16개 p를 Holm으로 묶는다. IPA는 전체 평균과 3점 두 기준이다.",
            "유의는 반올림 전 Holm p < 0.05이다. 신뢰구간은 보정하지 않은 개별 구간이다.",
        ),
        new_code_cell(H1_CODE),
        _section(
            "[7] 집단 차이(H2~H6)",
            "팀, 역할, 경력, 도구, 제작 대상에 따라 미리 정한 점수가 다른가.",
            "두 집단은 Welch t, 세 집단 이상은 Welch ANOVA와 Games–Howell이다. 효과크기는 Hedges g 또는 ω²이다. 가설 5개의 p를 한 Holm 가족으로 묶는다. 만족도만 비교하는 방식을 쓰지 않고, 기획서 2장에서 가설마다 미리 정한 점수 종류(중요도, 만족도, 격차)를 쓴다.",
            "그림의 n은 신뢰구간 위에 적는다. 30명 미만 집단이 있으면 그 비교는 본분석 결론에서 빼는 규칙을 따른다.",
        ),
        new_code_cell(GROUP_CODE),
        _section(
            "[8] 기능 반응(Kano)",
            "네 기능은 매력적인가, 없으면 안 되는가.",
            "있을 때·없을 때 응답으로 A·O·M·I·R·Q를 정하고 범주 비율과 CS+·CS−를 계산한다.",
            "비율의 분모는 그 기능의 유효 응답이다. F 또는 D가 빈칸이면 그 사람은 빠진다.",
        ),
        new_code_cell(KANO_CODE),
        _section(
            "[9] 만족도 16문항 상관",
            "만족도 문항은 서로 같이 움직이나.",
            "고유 120쌍만 본다. 둘 다 있는 응답만 쓰고 Spearman ρ를 순열검정 9,999회(양측)로 본다. 시드는 20261124+쌍 번호이다. 120개 p만 Holm으로 묶는다.",
            "16×16 ρ 행렬과 Holm 유의 쌍만 보여 준다. 120쌍 전체는 09_corr_satisfaction.csv이다.",
        ),
        new_code_cell(CORR_CODE),
        _section(
            "[9-2] 종합 3문항 상관",
            "지금 도구에 대한 만족·계속 사용과 새 도구를 써 볼 의향은 같은 방향인가.",
            "O1·O2·O3의 3쌍이다. 방법은 [9]와 같고, 시드는 20261124+1000+쌍 번호이다. Holm은 이 3쌍만 따로 묶는다.",
            "세 쌍의 ρ, Holm p, n을 같이 본다.",
        ),
        new_code_cell(OUTCOME_CODE),
        _section(
            "[10] 행동과의 관계(H7·H8)",
            "편집 만족도가 낮을수록 결과를 작업에 쓰기까지 오래 걸리나. 그 차이는 새 도구 의향과 같이 가나.",
            "H7은 E1_S·E2_S와 채택 시간 구간의 Spearman이다. H8은 격차를 넣은 HC3 회귀와 Wald F이다. 두 Spearman과 결합 검정을 Holm 3개로 묶는다.",
            "계수는 항목 짧은 이름과 역할·경력 이름으로 읽는다.",
        ),
        new_code_cell(BEHAVIOR_CODE),
        _section(
            "[11] 먼저 좋아져야 할 항목",
            "응답자는 어떤 항목을 먼저 고치라고 골랐나. 역할마다 다른가.",
            "선택 1, 미선택 0. 선택률의 분모는 이 문항의 유효 응답자이다.",
            "전체 선택률과 역할별 표를 같이 본다.",
        ),
        new_code_cell(PRIORITY_CODE),
        _section(
            "[12] 서술형 TF",
            "자유 의견에서 어떤 단어가 반복되나. 역할마다 다른가.",
            "문항별로 TF, 언급자 수, 언급률을 낸 뒤 막대와 워드클라우드를 그린다. 워드클라우드 크기는 출현 횟수이며 보조 자료이다. 역할 비교는 1,000단어당 빈도이다.",
            "역할 표는 문항마다 상위 15단어와 1,000단어당 빈도이다. 전체 역할 표는 10_tf_role.csv이다. 예시 문장은 가상 응답이다.",
        ),
        new_code_cell(TF_CODE),
        _section(
            "[13] 기능 후보 규칙",
            "기획서 8장의 네 규칙 중 몇 개를 채운 항목이 후보인가.",
            "격차의 Holm 유의, 중요도 평균이 높은 쪽, Kano 당연·일원, 우선 선택 상위가 각 규칙이다. 3개 이상을 후보로 둔다.",
            "충족수가 큰 항목이 앞이고, 같으면 평균 차이가 큰 항목이 앞이다.",
        ),
        new_code_cell(CANDIDATE_CODE),
        _section(
            "[14] 분석 확인",
            "심어 둔 차이를 80% 이상 찾으려면 몇 명이 필요한가. 두 비율 0.35와 0.43은 그룹당 몇 명인가.",
            "1,000회 반복 결과는 저장된 표를 보여 준다. `RUN_SIM`이 True일 때만 다시 계산하며, 그때는 오래 걸린다. A/B 표본수는 이 칸에서 식으로 다시 계산한다. 군집은 ICC 0.05와 0.10, 군집 크기 4이다.",
            "확인율 표는 행이 검정, 열이 n이다. 맨 왼쪽은 기대(있음/없음)이다. 추가실행 행도 같은 표에 들어간다. 전체 숫자는 12_sim_summary.csv이다.",
        ),
        new_code_cell(CHECK_CODE),
        _section(
            "[15] 결과 내려받기",
            "표와 그림과 설정을 한 파일로 받을 수 있는가.",
            "CSV는 반올림하지 않는다. 원자료와 서술형 원문, 예시 문장은 넣지 않는다.",
            "ZIP 안의 settings.json에 시드, 순열 횟수, 설문 버전, 유효 행 수가 있다.",
        ),
        new_code_cell(ZIP_CODE),
        new_markdown_cell(DOCS),
    ])
    notebook = new_notebook(cells=cells)
    notebook.metadata["kernelspec"] = {
        "display_name": "Python 3",
        "language": "python",
        "name": "python3",
    }
    notebook.metadata["language_info"] = {"name": "python", "pygments_lexer": "ipython3"}
    return notebook


POSTING_SETUP = r'''
import sys
from pathlib import Path

import pandas as pd
from IPython.display import Image, display

HERE = Path.cwd().resolve()
ROOT = HERE
for candidate in [HERE, *HERE.parents]:
    if (candidate / "04_분석" / "lib" / "text_analysis.py").exists():
        ROOT = candidate
        break
for folder in ("04_분석/lib", "04_분석", "03_데이터/scripts", "02_설문"):
    path = str((ROOT / folder).resolve())
    if path not in sys.path:
        sys.path.insert(0, path)

from common import table_dir, figure_dir


def show_csv(name, columns=None):
    frame = pd.read_csv(table_dir() / name, encoding="utf-8-sig")
    if columns:
        frame = frame[columns]
    display(frame)
    return frame


def show_fig(name):
    display(Image(filename=str(figure_dir() / name)))


def article_notice(folder):
    folder = Path(folder)
    files = sorted(folder.glob("*.txt")) if folder.exists() else []
    if not files:
        return "기사 본문은 저작권 때문에 공개하지 않음. 목록과 수집 코드로 다시 모을 수 있음"
    return ""


def tracking_table():
    source = (ROOT / "03_데이터" / "corpus" / "build_tracking.py").read_text(encoding="utf-8")
    start = source.index("link = pd.DataFrame(")
    end = source.index("rules = pd.DataFrame(")
    space = {"pd": pd}
    exec(source[start:end], space)
    return space["link"]


def fmt2(value):
    text = f"{float(value):.2f}"
    return "0.00" if text == "-0.00" else text


posting_files = sorted((ROOT / "03_데이터" / "corpus" / "postings").glob("*.txt"))
nexon_files = [path for path in posting_files if "넥슨" in path.name]
catalog = pd.read_csv(ROOT / "03_데이터" / "corpus" / "articles.csv", encoding="utf-8-sig")
print(
    f"공고 {len(posting_files)}건(넥슨 {len(nexon_files)}, 다른 회사 {len(posting_files) - len(nexon_files)}), "
    f"기사 {len(catalog)}건({catalog['시기'].nunique()}시기)"
)
print("확인일: 지원 공고 원문 저장 2026-11-17, 공고 8건 확인 2026-11-24, 기사 목록 2026-11-24, 본문 수집 2026-12-18. 지원 공고는 2026-12-18 저녁 다시 확인했을 때 마감되어 조회되지 않음")
notice = article_notice(ROOT / "03_데이터" / "corpus" / "articles")
print(notice or f"기사 본문 파일 {len(list((ROOT / '03_데이터' / 'corpus' / 'articles').glob('*.txt')))}건은 이 컴퓨터에만 있고 노트북에는 넣지 않는다.")
'''


def _post_section(title, curious, method, how):
    return _section(title, curious, method, how)


def build_posting():
    cells = [
        new_markdown_cell(
            "# 채용 공고·기사 텍스트\n\n"
            "자료: 공고 8건(넥슨 2, 다른 회사 6), 기사 20건(3시기). "
            "확인일: 지원 공고 원문 저장 2026-11-17, 공고 8건 확인 2026-11-24, 기사 목록 2026-11-24, 본문 수집 2026-12-18. 지원 공고는 2026-12-18 저녁 다시 확인했을 때 마감되어 조회되지 않음.\n\n"
            "기사 본문은 저작권 때문에 공개하지 않는다. 목록과 수집 코드로 다시 모을 수 있고, "
            "결과에는 단어 수 같은 집계만 둔다.\n\n"
            "다시 실행: 저장소 안에서 위에서부터 실행한다. 기사 본문 폴더가 없으면 저장된 집계 표와 그림을 보여주고 그 이유를 출력한다.\n\n"
            "결과 문장의 상관·평균·통계량은 소수 둘째, 횟수는 정수이다. 문장은 표를 읽어 다시 만든다.\n"
        ),
        new_code_cell(POSTING_SETUP),
        _post_section(
            "공고 TF-IDF",
            "지원 공고는 어떤 단어를 앞세우나.",
            "이미 나눈 공고 토큰의 TF-IDF 상위 단어이다.",
            "순위 1이 그 공고에서 상대적으로 큰 단어이다. 공고 문장은 회사가 쓴 문장이다.",
        ),
        new_code_cell(
            "# [표 먼저]\n"
            "tfidf = show_csv('11_posting_tfidf.csv')\n"
            "top = tfidf[tfidf['비교'] == 'P01'].iloc[0]\n"
            "print(f\"P01 1위는 {top['단어']}이고 TF-IDF는 {fmt2(top['tfidf'])}이다.\")\n"
            "print(\"공고가 앞세우는 단어는 회사가 적은 문장이다. 이용자가 말한 필요가 아니다.\")\n"
            "# [그래프 다음]\n"
            "show_fig('11_tfidf_P01.png')\n"
        ),
        _post_section(
            "넥슨 대 다른 공고",
            "넥슨 공고는 다른 공고보다 어떤 단어를 더 쓰나.",
            "같은 TF-IDF 표에서 비교 집단별 1위를 읽는다.",
            "막대는 저장된 그림이다. 단어 차이는 공고 문장 차이이지 이용자 의견이 아니다.",
        ),
        new_code_cell(
            "# [표 먼저]\n"
            "for name, part in tfidf.groupby('비교', sort=False):\n"
            "    row = part.iloc[0]\n"
            "    print(f\"{name} 1위 {row['단어']} TF-IDF {fmt2(row['tfidf'])}\")\n"
            "gap = tfidf[tfidf['비교'] == '넥슨평균-나머지평균'].iloc[0]\n"
            "print(f\"넥슨 평균에서 나머지 평균을 뺀 값이 가장 큰 단어는 {gap['단어']}이고 차이는 {fmt2(gap['tfidf'])}이다.\")\n"
            "print(\"같은 웹 프론트엔드 공고라도 앞세우는 단어가 다르다. 이 차이는 공고 문장의 차이이다.\")\n"
            "# [그래프 다음]\n"
            "show_fig('11_nexon_vs_others.png')\n"
        ),
        _post_section(
            "공고 문장 네트워크",
            "어떤 단어가 같은 문장에 같이 나오나.",
            "같은 문장에 함께 나온 횟수가 기준 이상인 쌍만 선으로 잇는다.",
            "선 수가 너무 많으면 기준 문장 수를 올려 다시 그린 결과이다.",
        ),
        new_code_cell(
            "# [표 먼저]\n"
            "edges = show_csv('11_cooccur_edges.csv')\n"
            "print(f\"공고 같은 문장 선 {len(edges)}개\")\n"
            "print(\"선은 한 문장 안에 같이 나온 단어 쌍이다. 공고 문장은 회사가 쓴 문장이다.\")\n"
            "# [그래프 다음]\n"
            "show_fig('11_network.png')\n"
        ),
        _post_section(
            "공고 문장→설문 항목 추적표",
            "공고의 문장 요지는 어떤 설문 항목으로 이어지나.",
            "수집 때 만든 연결 표를 읽는다. 기사 본문 문장은 넣지 않는다.",
            "연결한 설문 항목 열이 기획서의 가설·기능과 맞는지 본다.",
        ),
        new_code_cell(
            "# [표 먼저]\n"
            "link = tracking_table()\n"
            "display(link)\n"
            "print(f\"연결 행 {len(link)}개\")\n"
            "print(\"공고 문장 요지를 설문 항목으로 이어 가설과 기능 범위를 정했다. 기사 본문 문장은 넣지 않았다.\")\n"
        ),
        _post_section(
            "기사 시기별 단어",
            "시기마다 어떤 단어가 많이 나오나.",
            "기사 본문이 없으면 저장된 집계만 보여 준다. 본문 문장은 출력하지 않는다.",
            "건수와 단어 수는 표의 숫자이다.",
        ),
        new_code_cell(
            "# [표 먼저]\n"
            "notice = article_notice(ROOT / '03_데이터' / 'corpus' / 'articles')\n"
            "if notice:\n"
            "    print(notice)\n"
            "period = show_csv('11_article_period.csv')\n"
            "seen = []\n"
            "bits = []\n"
            "for name in period['시기']:\n"
            "    if name in seen:\n"
            "        continue\n"
            "    seen.append(name)\n"
            "    row = period[period['시기'] == name].iloc[0]\n"
            "    bits.append(f\"{name} {int(row['기사수'])}건 {int(row['전체단어수'])}단어\")\n"
            "print('기사 시기별 빈도: ' + ', '.join(bits) + '. 기사 문장은 넣지 않았다.')\n"
            "themes = {\n"
            "    '① CMB(3~4월)': ['사업', '전략'],\n"
            "    '② NDC 26(6월)': ['개발', 'AI', '활용'],\n"
            "    '③ 7~11월': ['이용자', '수용', '연구'],\n"
            "}\n"
            "for name in seen:\n"
            "    part = period[period['시기'] == name].sort_values('순위')\n"
            "    words = part['단어'].head(5).tolist()\n"
            "    print(f\"{name} 상위 5단어: {', '.join(words)}\")\n"
            "    hit = [word for word in themes[name] if word in words]\n"
            "    if hit:\n"
            "        print(f\"{name} 상위 5단어에 있는 주제어: {', '.join(hit)}\")\n"
            "print('상위 5단어에 없는 주제어는 해석 문장에 넣지 않았다.')\n"
            "# [그래프 다음]\n"
            "show_fig('11_article_period.png')\n"
        ),
        _post_section(
            "공고 핵심어의 기사 언급",
            "공고에서 큰 단어가 기사 시기별로도 나오나.",
            "공고 TF-IDF 상위 단어를 기사 집계 표에서 찾는다.",
            "0이면 그 시기 집계에는 없다. 기사 문장은 보여 주지 않는다.",
        ),
        new_code_cell(
            "# [표 먼저]\n"
            "keyterms = show_csv('11_article_keyterms.csv')\n"
            "words = tfidf[tfidf['비교'] == 'P01'].sort_values('순위')['단어'].head(10).tolist()\n"
            "part = keyterms[keyterms['단어'].isin(words)]\n"
            "display(part)\n"
            "totals = keyterms.groupby('단어')['언급기사수'].sum()\n"
            "seen_words = [word for word in words if int(totals.get(word, 0)) > 0]\n"
            "missing_words = [word for word in words if int(totals.get(word, 0)) == 0]\n"
            "print('기사에 한 번 이상 나온 단어: ' + ', '.join(seen_words))\n"
            "print('기사 20건 모두에 한 번도 나오지 않은 단어: ' + ', '.join(missing_words))\n"
            "screen = {'편집', '웹', '애플리케이션'}\n"
            "if screen <= set(missing_words):\n"
            "    print('공고의 화면·편집 관련 단어는 기사에 나오지 않는다. 기사는 회사 전략·행사·연구를 다루고, 웹 편집 도구라는 구체적 요구는 공고에만 있다')\n"
            "# [그래프 다음]\n"
            "show_fig('11_article_keyterms.png')\n"
        ),
        _post_section(
            "기사 문장 네트워크",
            "기사에서 같은 문장에 같이 나온 단어는 무엇인가.",
            "저장된 선 목록만 읽는다. 기준 문장 수는 표에 있다.",
            "선 수가 60을 넘지 않도록 기준을 올린 결과이다. 기사 문장은 넣지 않았다.",
        ),
        new_code_cell(
            "# [표 먼저]\n"
            "article_edges = show_csv('11_article_cooccur_edges.csv')\n"
            "threshold = int(article_edges['기준_문장수'].iloc[0])\n"
            "print(f\"같은 문장 기준 {threshold}문장, 선 {len(article_edges)}개. 기사 문장은 넣지 않았다.\")\n"
            "print('선은 기사에서 같은 문장에 같이 나온 단어 쌍이고, 문장 자체는 결과에 넣지 않았다.')\n"
            "# [그래프 다음]\n"
            "show_fig('11_article_network.png')\n"
        ),
    ]
    notebook = new_notebook(cells=cells)
    notebook.metadata["kernelspec"] = {
        "display_name": "Python 3",
        "language": "python",
        "name": "python3",
    }
    notebook.metadata["language_info"] = {"name": "python", "pygments_lexer": "ipython3"}
    return notebook


def main():
    colab = ROOT / "04_분석" / "05_기말과제_AI생성도구_통계분석_상관_TF.ipynb"
    posting = ROOT / "04_분석" / "05b_공고기사_텍스트분석.ipynb"
    nbformat.write(build_colab(), colab)
    nbformat.write(build_posting(), posting)
    print(colab.name, len(build_colab().cells))
    print(posting.name, len(build_posting().cells))


if __name__ == "__main__":
    main()
