"""분석 결과가 기획서의 기대와 라이브러리 값과 어디서 다른지 적는다.

기대와 다르면 분석 식을 고치지 않는다. 실제 값을 실패로 남긴다.
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats
import statsmodels.stats.multitest as mt
import statsmodels.stats.oneway as oneway

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "04_분석" / "lib"))
sys.path.insert(0, str(ROOT / "03_데이터" / "scripts"))

import stats_tools as st
from common import figure_dir, out_dir, processed_dir, read_table

TABLES = [
    "01_respondents.csv", "01_exclusion.csv", "01_behavior_bands.csv", "02_item_desc.csv", "03_h1_gap.csv",
    "04_ipa.csv", "05_h2_h6.csv", "05_games_howell.csv", "06_kano.csv", "06_kano_team.csv",
    "07_h7.csv", "08_h8_coef.csv", "08_h8_test.csv", "08b_h7_h8_holm.csv",
    "09_priority.csv", "09_priority_role.csv", "09_corr_satisfaction.csv", "09b_corr_outcomes.csv",
    "10_priority_table.csv",
    "10_tf_T1.csv", "10_tf_T2.csv", "10_tf_T3.csv", "10_tf_role.csv",
    "11_posting_tfidf.csv", "11_posting_tf.csv", "11_tech_terms.csv", "11_cooccur_edges.csv",
    "11_article_period.csv", "11_article_keyterms.csv", "11_article_cooccur_edges.csv",
    "12_sim_summary.csv", "12_ab_sample_size.csv",
]
FIGURES = [
    "01_exclusion_flow.png", "01_groups.png", "02_item_dist.png", "03_gap_rank.png",
    "04_ipa_mean.png", "04_ipa_3pt.png",
    "05_groups_H2.png", "05_groups_H3.png", "05_groups_H4.png", "05_groups_H5.png", "05_groups_H6.png",
    "01_behavior_bands.png",
    "06_kano_bar.png", "06_kano_coef.png", "07_E1S_adopt_band.png", "08_coef.png", "09_priority.png",
    "09_corr_heatmap.png", "09_corr_pairs.png", "09b_corr_outcomes.png",
    "10_tf_T1.png", "10_tf_T2.png", "10_tf_T3.png",
    "10_wordcloud_T1.png", "10_wordcloud_T2.png", "10_wordcloud_T3.png",
    "11_tfidf_P01.png", "11_nexon_vs_others.png", "11_network.png",
    "11_article_period.png", "11_article_keyterms.png", "11_article_network.png",
    "12_power_curve.png",
]
PUBLIC = {
    "11_tfidf_P01.png", "11_nexon_vs_others.png", "11_network.png",
    "11_article_period.png", "11_article_keyterms.png", "11_article_network.png",
}


class Report:
    def __init__(self):
        self.passed = []
        self.failed = []

    def check(self, name, ok, actual):
        if ok:
            self.passed.append(name)
            print(f"통과: {name}")
        else:
            self.failed.append((name, actual))
            print(f"실패: {name} / 실제 {actual}")


def _close(a, b):
    if not (np.isfinite(a) and np.isfinite(b)):
        return False
    return abs(float(a) - float(b)) < 5e-11


def _library(report, survey):
    pair = survey[["E1_I", "E1_S"]].apply(pd.to_numeric, errors="coerce").dropna()
    own = st.paired_t(pair["E1_I"], pair["E1_S"])
    lib = stats.ttest_rel(pair["E1_I"], pair["E1_S"])
    report.check("paired_t", _close(own["t"], lib.statistic) and _close(own["p"], lib.pvalue), (own["t"], lib.statistic, own["p"], lib.pvalue))

    art = pd.to_numeric(survey.loc[survey["role_code"] == "art", "G2_I"], errors="coerce").dropna()
    rest = pd.to_numeric(survey.loc[survey["role_code"] != "art", "G2_I"], errors="coerce").dropna()
    own = st.welch_t(art, rest)
    lib = stats.ttest_ind(art, rest, equal_var=False)
    report.check("welch_t", _close(own["t"], lib.statistic) and _close(own["p"], lib.pvalue) and _close(own["df"], lib.df), (own["t"], own["p"], own["df"]))

    groups = [
        pd.to_numeric(survey.loc[survey["team_size"] == label, "T4_I"], errors="coerce").dropna().to_numpy()
        for label in survey["team_size"].dropna().unique()
    ]
    own = st.welch_anova(groups)
    lib = oneway.anova_oneway(groups, use_var="unequal")
    report.check(
        "welch_anova",
        _close(own["f"], lib.statistic) and _close(own["p"], lib.pvalue) and _close(own["df2"], lib.df_denom),
        (own["f"], float(lib.statistic), own["p"], float(lib.pvalue)),
    )

    pvals = read_table("03_h1_gap.csv")["p"].to_numpy()
    own = st.holm(pvals)
    lib = mt.multipletests(pvals, method="holm")[1]
    report.check("holm", bool(np.all([_close(a, b) for a, b in zip(own, lib)])), list(zip(own, lib))[:3])

    own = st.spearman(survey["E1_S"], survey["adopt_min_band"])
    lib = stats.spearmanr(survey["E1_S"], survey["adopt_min_band"], nan_policy="omit")
    report.check("spearman", _close(own["rho"], lib.statistic) and _close(own["p"], lib.pvalue), (own["rho"], lib.statistic, own["p"], lib.pvalue))
    report.check("H7 방향", bool(own["rho"] < 0), {"rho": own["rho"], "p": own["p"], "n": own["n"]})


def _hypotheses(report):
    h1 = read_table("03_h1_gap.csv")
    top = set(h1.head(4)["항목"])
    report.check("H1 상위 4개", top == {"E1", "T2", "P1", "G1"}, list(h1.head(4)["항목"]))
    wanted = h1[h1["항목"].isin(["E1", "T2", "P1", "G1"])]
    report.check("H1 네 항목 p_holm < .05", bool((wanted["p_holm"] < 0.05).all()), wanted[["항목", "차이", "p_holm"]].to_dict("records"))
    p3 = h1.loc[h1["항목"] == "P3"].iloc[0]
    report.check("H1 P3 p_holm >= .05", bool(p3["p_holm"] >= 0.05), {"차이": p3["차이"], "p_holm": p3["p_holm"]})

    groups = read_table("05_h2_h6.csv")
    expectations = {
        "H2": "6명 이상",
        "H4": "현업 3년 초과",
        "H5": "엔진·편집 툴 안의 내장 기능",
    }
    for name, target in expectations.items():
        part = groups[groups["가설"] == name]
        row = part.iloc[0]
        best = part.loc[part["평균"].idxmax(), "집단"]
        ok = bool(row["p_holm"] < 0.05 and best == target)
        report.check(name, ok, {"p_holm": row["p_holm"], "최고": best, "방향": row["방향"], "효과": row["효과"]})
    h3 = groups[groups["가설"] == "H3"]
    art = float(h3.loc[h3["집단"] == "아트 (원화·일러스트·UI·3D)", "평균"].iloc[0])
    rest = float(h3.loc[h3["집단"] == "나머지", "평균"].iloc[0])
    report.check("H3", bool(h3.iloc[0]["p_holm"] < 0.05 and art > rest), {"p_holm": h3.iloc[0]["p_holm"], "아트": art, "나머지": rest, "g": h3.iloc[0]["효과"]})
    h6 = groups[groups["가설"] == "H6"].iloc[0]
    report.check("H6", bool(h6["p_holm"] >= 0.05), {"p_holm": h6["p_holm"], "g": h6["효과"]})

    kano = read_table("06_kano.csv").set_index("기능")["최빈"].to_dict()
    report.check("Kano", kano == {"K1": "O", "K2": "M", "K3": "A", "K4": "I"}, kano)
    priority = read_table("10_priority_table.csv")
    names = priority.loc[priority["후보"] == "후보", "항목"].tolist()
    report.check("우선순위 후보에 E1", "E1" in names, names)
    ab = read_table("12_ab_sample_size.csv")
    per_group = int(ab.dropna(subset=["기획서_그룹당"]).iloc[0]["그룹당"])
    report.check("A/B 그룹당 583", per_group == 583, per_group)
    bad_csv = []
    for path in sorted((out_dir() / "tables").glob("*.csv")):
        frame = pd.read_csv(path, encoding="utf-8-sig")
        if len(frame.columns) == 0 or str(frame.columns[0]).startswith("#"):
            bad_csv.append(path.name)
    report.check("CSV 첫 행이 머리글", not bad_csv, bad_csv)


def _files(report):
    table_dir = out_dir() / "tables"
    missing = [name for name in TABLES if not (table_dir / name).exists()]
    report.check("3~12단계 표", not missing, missing)
    missing_fig = [name for name in FIGURES if not (figure_dir() / name).exists()]
    report.check("3~12단계 그림", not missing_fig, missing_fig)
    log_path = out_dir() / "figure_log.csv"
    if not log_path.exists():
        report.check("그림 표시 기록", False, "figure_log.csv 없음")
        return
    log = pd.read_csv(log_path, encoding="utf-8-sig").set_index("file")
    bad = []
    for name in FIGURES:
        if name not in log.index:
            bad.append(name + " 기록 없음")
            continue
        text = str(log.loc[name, "watermark"])
        if name in PUBLIC:
            if "실제 공개 자료" not in text:
                bad.append(name)
        elif "교육용 합성데이터" not in text:
            bad.append(name)
    report.check("설문 그림 합성데이터 표시", not bad, bad)


def run_checks():
    report = Report()
    survey = pd.read_csv(processed_dir() / "survey_clean.csv", encoding="utf-8-sig")
    _library(report, survey)
    _hypotheses(report)
    _files(report)
    print(f"통과 {len(report.passed)} / 실패 {len(report.failed)}")
    return report


if __name__ == "__main__":
    result = run_checks()
    if result.failed:
        raise SystemExit(1)
