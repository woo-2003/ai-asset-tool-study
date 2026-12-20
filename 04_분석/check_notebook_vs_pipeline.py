"""Colab 노트북 결과와 파이프라인 표·results.json을 비교한다.

노트북은 저장소를 import하지 않고, LOCAL_INPUT으로 넘긴 엑셀만 읽는다.
"""
import json
import os
import re
import shutil
import sys
import tempfile
from pathlib import Path

import nbformat
import pandas as pd
from nbclient import NotebookClient

ROOT = Path(__file__).resolve().parents[1]
NOTEBOOK = ROOT / "04_분석" / "05_기말과제_AI생성도구_통계분석_상관_TF.ipynb"
PIPELINE = ROOT / "04_분석" / "out" / "tables"
RESULTS = ROOT / "04_분석" / "out" / "results.json"
SOURCE_XLSX = ROOT / "03_데이터" / "raw" / "03_설문응답_더미데이터.xlsx"

EXPECTED = [
    "01_exclusion.csv",
    "01_respondents.csv",
    "01_behavior_bands.csv",
    "02_item_desc.csv",
    "03_h1_gap.csv",
    "04_ipa.csv",
    "05_h2_h6.csv",
    "05_games_howell.csv",
    "06_kano.csv",
    "06_kano_team.csv",
    "07_h7.csv",
    "08_h8_coef.csv",
    "08_h8_test.csv",
    "08b_h7_h8_holm.csv",
    "09_priority.csv",
    "09_priority_role.csv",
    "09_corr_satisfaction.csv",
    "09b_corr_outcomes.csv",
    "10_priority_table.csv",
    "10_tf_T1.csv",
    "10_tf_T2.csv",
    "10_tf_T3.csv",
    "10_tf_role.csv",
    "12_ab_sample_size.csv",
]
P_COLUMNS = {"p", "Holm p", "p_holm", "Holm 보정 p값"}
PATH_RE = re.compile(r"D:\\|D:/|nexon_internship")
IMPORT_RE = re.compile(
    r"sys\.path\.insert\([^)\n]*(03_데이터|04_분석)|"
    r"(?:import|from)\s+04_분석|04_분석/lib"
)


def _read(path):
    return pd.read_csv(path, encoding="utf-8-sig")


def _compare_frame(left, right, name):
    if list(left.columns) != list(right.columns):
        return f"{name} 열 다름"
    if len(left) != len(right):
        return f"{name} 행 {len(left)}/{len(right)}"
    for column in left.columns:
        a = left[column]
        b = right[column]
        if pd.api.types.is_numeric_dtype(a) or pd.api.types.is_numeric_dtype(b):
            a_num = pd.to_numeric(a, errors="coerce")
            b_num = pd.to_numeric(b, errors="coerce")
            gap = (a_num - b_num).abs()
            gap = gap.mask(a_num.isna() & b_num.isna(), 0)
            worst = float(gap.max()) if len(gap) else 0.0
            limit = 1e-12 if column in P_COLUMNS or "p값" in str(column) or str(column).endswith(" p") else 1e-9
            if worst > limit:
                return f"{name} {column} 차이 {worst}"
        else:
            a_text = a.fillna("").astype(str)
            b_text = b.fillna("").astype(str)
            if not a_text.equals(b_text):
                mismatch = a_text != b_text
                for index in list(mismatch[mismatch].index)[:5]:
                    print(name, column, index, repr(a_text.iloc[index]), repr(b_text.iloc[index]))
                return f"{name} 문자 열 {column}"
    return ""


def _json_checks(folder, payload):
    """노트북이 쓴 표와 results.json의 주요 값을 직접 비교한다."""
    issues = []
    exclusion = _read(folder / "01_exclusion.csv")
    if int(exclusion.iloc[0]["처리 전 행 수"]) != payload["n_raw"]:
        issues.append("n_raw")
    kept = int(exclusion.loc[exclusion["단계"] == "중복 제출", "처리 후 행 수"].iloc[0])
    if kept != payload["n_clean"]:
        issues.append("n_clean")

    h1 = _read(folder / "03_h1_gap.csv")
    for item in payload["h1"]:
        row = h1.loc[h1["항목"] == item["항목"]].iloc[0]
        if abs(float(row["차이"]) - float(item["gap"])) > 1e-9:
            issues.append(f"h1 {item['항목']} gap")
        if abs(float(row["p_holm"]) - float(item["p_holm"])) > 1e-12:
            issues.append(f"h1 {item['항목']} p")
        if abs(float(row["dz"]) - float(item["dz"])) > 1e-9:
            issues.append(f"h1 {item['항목']} dz")

    ipa = _read(folder / "04_ipa.csv")
    for item in payload["ipa"]:
        row = ipa.loc[ipa["항목"] == item["항목"]].iloc[0]
        if row["사분면_평균기준"] != item["사분면_평균기준"] or row["사분면_3점기준"] != item["사분면_3점기준"]:
            issues.append(f"ipa {item['항목']}")

    groups = _read(folder / "05_h2_h6.csv")
    for item in payload["hypotheses"]:
        if not str(item["id"]).startswith("H") or item["id"] in {"H7_E1_S", "H7_E2_S", "H8"} or "_" in str(item["id"]):
            continue
        part = groups[groups["가설"] == item["id"]]
        if part.empty:
            continue
        if abs(float(part.iloc[0]["p_holm"]) - float(item["p_holm"])) > 1e-12:
            issues.append(f"hyp {item['id']}")

    kano = _read(folder / "06_kano.csv")
    for item in payload["kano"]:
        row = kano.loc[kano["기능"] == item["기능"]].iloc[0]
        if row["최빈"] != item["최빈"]:
            issues.append(f"kano {item['기능']}")
        if abs(float(row["CS+"]) - float(item["CS+"])) > 1e-9:
            issues.append(f"kano CS+ {item['기능']}")

    priority = _read(folder / "10_priority_table.csv")
    candidates = priority.loc[priority["후보"] == "후보", "항목"].tolist()
    if candidates != payload["candidate"]:
        issues.append("candidate")

    ab = _read(folder / "12_ab_sample_size.csv")
    per_group = int(ab.dropna(subset=["기획서_그룹당"]).iloc[0]["그룹당"])
    if per_group != payload["ab"]["per_group"]:
        issues.append("ab")

    corr = _read(folder / "09_corr_satisfaction.csv")
    block = payload["corr_satisfaction"]
    if int(len(corr)) != block["n_pairs"] or int((corr["유의"] == "예").sum()) != block["n_holm_sig"]:
        issues.append("corr_satisfaction")
    ranked = corr.assign(_abs=corr["ρ"].abs()).sort_values(
        ["_abs", "문항 A", "문항 B"], ascending=[False, True, True]
    )
    for saved, row in zip(block["top_abs_rho"], ranked.head(5).to_dict(orient="records")):
        if saved["a"] != row["문항 A"] or saved["b"] != row["문항 B"]:
            issues.append("corr top")
        if abs(float(saved["rho"]) - float(row["ρ"])) > 1e-12:
            issues.append("corr rho")
        if abs(float(saved["p_holm"]) - float(row["Holm p"])) > 1e-12:
            issues.append("corr p")

    outcomes = _read(folder / "09b_corr_outcomes.csv")
    for saved, (_, row) in zip(payload["corr_outcomes"]["pairs"], outcomes.iterrows()):
        if saved["a"] != row["문항 A"] or saved["b"] != row["문항 B"]:
            issues.append("outcome pair")
        if abs(float(saved["rho"]) - float(row["ρ"])) > 1e-12:
            issues.append("outcome rho")
        if abs(float(saved["p"]) - float(row["p"])) > 1e-12:
            issues.append("outcome p")
        if abs(float(saved["p_holm"]) - float(row["Holm p"])) > 1e-12:
            issues.append("outcome holm")
        if bool(saved["sig"]) != (row["유의"] == "예"):
            issues.append("outcome sig")

    summary = _read(PIPELINE / "12_sim_summary.csv")
    sim_n = payload["sim"]["n_for_80pct"]["n"]
    reached = summary[(summary["검정"] != "H6") & (summary["확인율"] >= 0.8)] if "확인율" in summary.columns else summary
    if sim_n is not None and "n" in summary.columns:
        if int(sim_n) not in set(int(value) for value in summary["n"]):
            issues.append("sim")
    return issues


def _scan(notebook_text):
    """실행되는 칸만 저장소 import를 검사한다.

    %%writefile 칸은 원본 파일을 글자로 복사한 것이다. 생성 스크립트 원본의
    경로 삽입은 그 파일을 스크립트로 실행할 때의 코드이고, 노트북이 저장소를 불러오는 코드가 아니다.
    """
    notebook = json.loads(notebook_text)
    hits = []
    for cell in notebook["cells"]:
        source = "".join(cell["source"])
        lines = source.splitlines()
        body = lines[1:] if lines and lines[0].startswith("#@title") else lines
        copied = bool(body and body[0].startswith("%%writefile"))
        if PATH_RE.search(source):
            hits.append("Windows 경로 또는 저장소 이름")
        if not copied and IMPORT_RE.search(source):
            hits.append("저장소 경로 import")
        for output in cell.get("outputs", []):
            rendered = json.dumps(output, ensure_ascii=False)
            if PATH_RE.search(rendered):
                hits.append("Windows 경로 또는 저장소 이름")
            if IMPORT_RE.search(rendered):
                hits.append("저장소 경로 import")
    return list(dict.fromkeys(hits))


def execute(notebook_path, out_dir, extra_env):
    nb = nbformat.read(notebook_path, as_version=4)
    previous = {key: os.environ.get(key) for key in extra_env}
    os.environ.update(extra_env)
    client = NotebookClient(
        nb,
        timeout=900,
        kernel_name="python3",
        resources={"metadata": {"path": str(out_dir)}},
    )
    try:
        client.execute()
    finally:
        for key, value in previous.items():
            if value is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = value
    nbformat.write(nb, notebook_path)
    return nb


def main():
    work = Path(tempfile.mkdtemp(prefix="nbcheck_"))
    copied = work / "survey.xlsx"
    shutil.copyfile(SOURCE_XLSX, copied)
    out_dir = work / "out"
    out_dir.mkdir()
    print("노트북 실행")
    execute(
        NOTEBOOK,
        work,
        {"LOCAL_INPUT": str(copied), "NOTEBOOK_OUT": str(out_dir)},
    )
    issues = []
    compared = 0
    for name in EXPECTED:
        produced = out_dir / name
        if not produced.exists():
            issues.append(f"{name} 없음")
            continue
        compared += 1
        message = _compare_frame(_read(produced), _read(PIPELINE / name), name)
        if message:
            issues.append(message)
    payload = json.loads(RESULTS.read_text(encoding="utf-8"))
    issues.extend(_json_checks(out_dir, payload))
    text = NOTEBOOK.read_text(encoding="utf-8")
    issues.extend(_scan(text))
    extra = [path.name for path in out_dir.glob("11_*.csv")]
    if extra:
        issues.append("공고·기사 표가 Colab 결과에 있음")
    print(f"비교 파일 {compared}개, 차이 {len(issues)}개")
    for item in issues:
        print(item)
    if issues:
        return 1
    print("차이 0")
    return 0


if __name__ == "__main__":
    sys.exit(main())
