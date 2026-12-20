"""더미데이터를 반복 생성해 검정이 심어 둔 차이를 얼마나 찾는지 본다.

시드 = 20261124 + 반복번호(1부터). 문제 행은 넣지 않는다.
맞힘 기준은 지시서 5장 표 그대로다. 집단이 30명 미만이어도 그 기준의 검정은 계산한다.
본분석 300명은 모든 비교 집단이 30명 이상이어서 30명 규칙을 그대로 적용했다.
"""
import importlib.util
import math
import time
import warnings

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import statsmodels.formula.api as smf
from scipy import stats

import figures
import spec
import stats_tools as st
from common import root, write_table

SIZES = (60, 100, 150, 200, 300)
BASE_SEED = 20261124
PLANTED_GAPS = ("E1", "T2", "P1", "G1")
NULLS = {"H1_P3", "H6"}


def _generator():
    path = root() / "03_데이터" / "raw" / "02_더미데이터_생성.py"
    module_spec = importlib.util.spec_from_file_location("dummy_gen", path)
    module = importlib.util.module_from_spec(module_spec)
    module_spec.loader.exec_module(module)
    return module.make_dataset


def _options(code):
    for name, _question, _kind, options in spec.BASIC:
        if name == code:
            return list(options)
    raise KeyError(code)


def _holm_hit(p_value, positive):
    if not np.isfinite(p_value):
        return 0
    return int(p_value < 0.05 and positive)


def _row(n, rep, name, p_value, p_holm, direction_ok, hit, expected):
    return {
        "n": n,
        "rep": rep,
        "검정": name,
        "p": p_value,
        "p_holm": p_holm,
        "방향맞음": direction_ok,
        "맞음": hit,
        "기대": expected,
        "거짓양성": int(expected == "없음" and np.isfinite(p_holm) and p_holm < 0.05),
    }


def evaluate(frame, n, rep):
    items = [code for code, _text in spec.ALL_ITEMS]
    p_values = []
    diffs = []
    for code in items:
        pair = frame[[f"{code}_I", f"{code}_S"]].apply(pd.to_numeric, errors="coerce").dropna()
        if len(pair) < 3:
            p_values.append(np.nan)
            diffs.append(np.nan)
            continue
        result = stats.ttest_rel(pair.iloc[:, 0], pair.iloc[:, 1])
        p_values.append(float(result.pvalue))
        diffs.append(float(pair.iloc[:, 0].mean() - pair.iloc[:, 1].mean()))
    filled = [1.0 if not np.isfinite(p) else p for p in p_values]
    adjusted = st.holm(filled)
    adjusted = [np.nan if not np.isfinite(p) else adj for p, adj in zip(p_values, adjusted)]
    rows = []
    for code in PLANTED_GAPS:
        index = items.index(code)
        direction = int(np.isfinite(diffs[index]) and diffs[index] > 0)
        rows.append(_row(
            n, rep, f"H1_{code}", p_values[index], adjusted[index], direction,
            _holm_hit(adjusted[index], direction == 1), "있음",
        ))
    index = items.index("P3")
    p3 = adjusted[index]
    rows.append(_row(
        n, rep, "H1_P3", p_values[index], p3,
        int(not (np.isfinite(p3) and p3 < 0.05)),
        int(not (np.isfinite(p3) and p3 < 0.05)),
        "없음",
    ))

    team = _options("team_size")
    career = _options("career")
    tool = _options("tool_type")
    role = _options("role")
    tests = []

    def grouped(column, outcome, labels):
        return [
            pd.to_numeric(frame.loc[frame[column] == label, outcome], errors="coerce").dropna().to_numpy()
            for label in labels
        ]

    t4 = grouped("team_size", "T4_I", team)
    anova = st.welch_anova(t4)
    tests.append(("H2", anova["p"], _highest(team, t4, team[2]), "있음"))

    art = pd.to_numeric(frame.loc[frame["role"] == role[0], "G2_I"], errors="coerce").dropna().to_numpy()
    rest = pd.to_numeric(frame.loc[frame["role"] != role[0], "G2_I"], errors="coerce").dropna().to_numpy()
    welch = st.welch_t(art, rest)
    tests.append(("H3", welch["p"], int(welch["mean_a"] > welch["mean_b"]) if np.isfinite(welch["mean_a"]) else 0, "있음"))

    gaps = grouped("career", "T2_G", career)
    anova = st.welch_anova(gaps)
    tests.append(("H4", anova["p"], _highest(career, gaps, career[2]), "있음"))

    sat = grouped("tool_type", "E1_S", tool)
    anova = st.welch_anova(sat)
    tests.append(("H5", anova["p"], _highest(tool, sat, tool[2]), "있음"))

    student = pd.to_numeric(frame.loc[frame["career"] == career[0], "P4_I"], errors="coerce").dropna().to_numpy()
    working = pd.to_numeric(frame.loc[frame["career"] != career[0], "P4_I"], errors="coerce").dropna().to_numpy()
    welch = st.welch_t(student, working)
    tests.append(("H6", welch["p"], 1, "없음"))

    family = [1.0 if not np.isfinite(item[1]) else item[1] for item in tests]
    family_adj = st.holm(family)
    family_adj = [
        np.nan if not np.isfinite(item[1]) else adj for item, adj in zip(tests, family_adj)
    ]
    for (name, p_value, direction, expected), p_holm in zip(tests, family_adj):
        if expected == "없음":
            hit = int(not (np.isfinite(p_holm) and p_holm < 0.05))
            direction_flag = hit
        else:
            hit = _holm_hit(p_holm, direction == 1)
            direction_flag = direction
        rows.append(_row(n, rep, name, p_value, p_holm, direction_flag, hit, expected))

    e1 = st.spearman(frame["E1_S"], frame["adopt_min_band"])
    e2 = st.spearman(frame["E2_S"], frame["adopt_min_band"])
    used = frame[["O3", "E1_G", "E2_G", "E3_G", "E4_G", "T4_G", "role", "career"]].dropna()
    if len(used) < 15:
        h8_p = np.nan
    else:
        try:
            with warnings.catch_warnings():
                warnings.simplefilter("ignore", RuntimeWarning)
                model = smf.ols(
                    "O3 ~ E1_G + E2_G + E3_G + E4_G + T4_G + C(role) + C(career)",
                    data=used,
                ).fit(cov_type="HC3")
                wald = model.wald_test(
                    "E1_G = 0, E2_G = 0, E3_G = 0, E4_G = 0, T4_G = 0",
                    use_f=True,
                    scalar=True,
                )
            h8_p = float(np.squeeze(wald.pvalue))
        except (ValueError, FloatingPointError, np.linalg.LinAlgError):
            h8_p = np.nan
    trio_p = [e1["p"], e2["p"], h8_p]
    trio_filled = [1.0 if not np.isfinite(p) else p for p in trio_p]
    trio = st.holm(trio_filled)
    trio = [np.nan if not np.isfinite(p) else adj for p, adj in zip(trio_p, trio)]
    rows.append(_row(
        n, rep, "H7", e1["p"], trio[0],
        int(np.isfinite(e1["rho"]) and e1["rho"] < 0),
        _holm_hit(trio[0], np.isfinite(e1["rho"]) and e1["rho"] < 0),
        "있음",
    ))
    rows.append(_row(
        n, rep, "H8", h8_p, trio[2],
        int(np.isfinite(trio[2]) and trio[2] < 0.05),
        int(np.isfinite(trio[2]) and trio[2] < 0.05),
        "있음",
    ))

    modes = []
    expected_mode = {"K1": "O", "K2": "M", "K3": "A", "K4": "I"}
    for code, answer in expected_mode.items():
        counts = frame[f"{code}_cat"].value_counts()
        modes.append(counts.index[0] if len(counts) else "")
    matched = int(modes == ["O", "M", "A", "I"])
    rows.append(_row(n, rep, "Kano", np.nan, np.nan, matched, matched, "있음"))
    return rows


def _highest(labels, arrays, target):
    means = []
    for values in arrays:
        means.append(float(np.mean(values)) if len(values) else np.nan)
    if not np.isfinite(means[labels.index(target)]):
        return 0
    target_mean = means[labels.index(target)]
    others = [value for label, value in zip(labels, means) if label != target and np.isfinite(value)]
    if not others:
        return 0
    return int(target_mean > max(others))


def summarize(rows):
    frame = pd.DataFrame(rows)
    summary = (
        frame.groupby(["n", "검정", "기대"], sort=False)
        .agg(확인율=("맞음", "mean"), 거짓양성률=("거짓양성", "mean"), 반복=("rep", "size"))
        .reset_index()
    )
    return summary


def conclusion(summary):
    planted = summary[summary["기대"] == "있음"]
    counts = {
        int(size): int((part["확인율"] >= 0.80).sum())
        for size, part in planted.groupby("n")
    }
    best = max(counts.values()) if counts else 0
    chosen = min(size for size, found in counts.items() if found == best) if counts else SIZES[-1]
    k = int(planted[planted["n"] == chosen].shape[0])
    nulls = summary[(summary["n"] == chosen) & (summary["기대"] == "없음")]
    fp = float(nulls["거짓양성률"].mean()) if len(nulls) else np.nan
    sentence = (
        f"응답자 {chosen}명부터 심어 둔 차이 {k}개 중 {best}개를 80% 이상 찾았고, "
        f"없는 차이를 있다고 한 비율은 {100 * fp:.1f}%였다."
    )
    return {"n": chosen, "k": k, "m": best, "fp": fp, "sentence": sentence}


POWER_COLORS = ["#1B4F72", "#148F77", "#B9770E", "#6C3483", "#922B21", "#0E6655", "#1A5276", "#7D3C98"]
POWER_MARKERS = ["o", "s", "D", "^", "v", "P", "X", "h"]
RIGHT_COLORS = ["#2C3E50", "#A04000"]
RIGHT_MARKERS = ["8", "*"]
H1_JOINT = ("H1_E1", "H1_T2", "H1_P1", "H1_G1")
LEFT_TESTS = ("H2", "H3", "H4", "H5", "H7", "H8", "Kano")
EXTRA_SIZES = (400, 500, 600)


def h1_joint_rate(rows):
    part = rows[rows["검정"].isin(H1_JOINT)].copy()
    if part.empty:
        return pd.DataFrame(columns=["n", "확인율"])
    wide = part.pivot_table(index=["n", "rep"], columns="검정", values="맞음", aggfunc="max")
    wide = wide.dropna(subset=list(H1_JOINT))
    hit = wide[list(H1_JOINT)].min(axis=1)
    rate = hit.groupby("n").mean().reset_index(name="확인율")
    return rate


def h4_conclusion(summary):
    part = summary[summary["검정"] == "H4"].sort_values("n")
    reached = part[part["확인율"] >= 0.80]
    if reached.empty:
        sentence = "600명까지 80%에 닿지 않음"
        target = None
    else:
        target = int(reached["n"].iloc[0])
        sentence = (
            f"경력별 차이(H4)처럼 효과가 작은 차이는 {target}명에서 확인율 80%에 닿았다. "
            f"따라서 실제 조사는 최소 {target}명을 목표로 한다."
        )
    return {"n": target, "sentence": sentence}


def power_figure(summary, rows):
    figures.font_name()
    fig, axes = plt.subplots(1, 2, figsize=(12.2, 5.4), dpi=150)
    left, right = axes
    series = [("H1", "H1 (E1·T2·P1·G1 모두 찾음)", h1_joint_rate(rows))]
    for name in LEFT_TESTS:
        part = summary[summary["검정"] == name].sort_values("n")
        series.append((name, name, part.rename(columns={"확인율": "확인율"})))
    for index, (name, label, part) in enumerate(series):
        if part.empty:
            continue
        left.plot(
            part["n"], part["확인율"] * 100,
            color=POWER_COLORS[index], marker=POWER_MARKERS[index],
            label=label, linewidth=1.4, markersize=5,
        )
    left.axhline(80, color="#888888", linestyle="--", linewidth=0.8)
    left.text(80, 73, "80%", color="#666666", fontsize=8, ha="left")
    left.set_title("있는 차이를 찾은 비율")
    left.set_ylim(0, 100)
    right_names = ("H1_P3", "H6")
    for index, name in enumerate(right_names):
        part = summary[summary["검정"] == name].sort_values("n")
        right.plot(
            part["n"], part["거짓양성률"] * 100,
            color=RIGHT_COLORS[index], marker=RIGHT_MARKERS[index],
            label=name, linewidth=1.4, markersize=6,
        )
    right.axhline(5, color="#888888", linestyle="--", linewidth=0.8)
    right.text(600, 8, "5%", color="#666666", fontsize=8, ha="right")
    right.set_title("없는 차이를 있다고 한 비율")
    right.set_ylim(0, 100)
    for ax in axes:
        ax.set_xlabel("응답자 수")
        ax.set_ylabel("비율 (%)")
        ax.set_xticks([60, 100, 150, 200, 300, 400, 500, 600])
        ax.tick_params(axis="x", labelsize=8)
    handles, labels = left.get_legend_handles_labels()
    extra_handles, extra_labels = right.get_legend_handles_labels()
    fig.legend(
        handles + extra_handles, labels + extra_labels,
        loc="center left", bbox_to_anchor=(0.80, 0.52), fontsize=8, frameon=False,
    )
    fig.suptitle("응답자 수에 따라 심어 둔 차이를 찾은 비율과 없는 차이를 있다고 한 비율")
    figures.save_fig(fig, "12_power_curve", "survey", rect=(0, 0.04, 0.78, 0.92))


def redraw_power(summary=None, rows=None):
    from common import read_table

    if summary is None:
        summary = read_table("12_sim_summary.csv")
    if rows is None:
        rows = read_table("12_sim_rows.csv")
    power_figure(summary, rows)
    figures.flush_log()


def evaluate_focus(frame, n, rep):
    """H4와 거짓양성 둘의 Holm을 유지하려고, 그 묶음에 들어가는 검정만 계산한다."""
    items = [code for code, _text in spec.ALL_ITEMS]
    p_values = []
    for code in items:
        pair = frame[[f"{code}_I", f"{code}_S"]].apply(pd.to_numeric, errors="coerce").dropna()
        if len(pair) < 3:
            p_values.append(np.nan)
            continue
        result = stats.ttest_rel(pair.iloc[:, 0], pair.iloc[:, 1])
        p_values.append(float(result.pvalue))
    filled = [1.0 if not np.isfinite(p) else p for p in p_values]
    adjusted = st.holm(filled)
    adjusted = [np.nan if not np.isfinite(p) else adj for p, adj in zip(p_values, adjusted)]
    index = items.index("P3")
    p3 = adjusted[index]
    rows = [_row(
        n, rep, "H1_P3", p_values[index], p3,
        int(not (np.isfinite(p3) and p3 < 0.05)),
        int(not (np.isfinite(p3) and p3 < 0.05)),
        "없음",
    )]

    team = _options("team_size")
    career = _options("career")
    tool = _options("tool_type")
    role = _options("role")

    def grouped(column, outcome, labels):
        return [
            pd.to_numeric(frame.loc[frame[column] == label, outcome], errors="coerce").dropna().to_numpy()
            for label in labels
        ]

    tests = []
    t4 = grouped("team_size", "T4_I", team)
    tests.append(("H2", st.welch_anova(t4)["p"], _highest(team, t4, team[2]), "있음"))
    art = pd.to_numeric(frame.loc[frame["role"] == role[0], "G2_I"], errors="coerce").dropna().to_numpy()
    rest = pd.to_numeric(frame.loc[frame["role"] != role[0], "G2_I"], errors="coerce").dropna().to_numpy()
    welch = st.welch_t(art, rest)
    tests.append(("H3", welch["p"], int(welch["mean_a"] > welch["mean_b"]) if np.isfinite(welch["mean_a"]) else 0, "있음"))
    gaps = grouped("career", "T2_G", career)
    tests.append(("H4", st.welch_anova(gaps)["p"], _highest(career, gaps, career[2]), "있음"))
    sat = grouped("tool_type", "E1_S", tool)
    tests.append(("H5", st.welch_anova(sat)["p"], _highest(tool, sat, tool[2]), "있음"))
    student = pd.to_numeric(frame.loc[frame["career"] == career[0], "P4_I"], errors="coerce").dropna().to_numpy()
    working = pd.to_numeric(frame.loc[frame["career"] != career[0], "P4_I"], errors="coerce").dropna().to_numpy()
    welch = st.welch_t(student, working)
    tests.append(("H6", welch["p"], 1, "없음"))
    family = [1.0 if not np.isfinite(item[1]) else item[1] for item in tests]
    family_adj = st.holm(family)
    family_adj = [np.nan if not np.isfinite(item[1]) else adj for item, adj in zip(tests, family_adj)]
    keep = {"H4", "H6"}
    for (name, p_value, direction, expected), p_holm in zip(tests, family_adj):
        if name not in keep:
            continue
        if expected == "없음":
            hit = int(not (np.isfinite(p_holm) and p_holm < 0.05))
            direction_flag = hit
        else:
            hit = _holm_hit(p_holm, direction == 1)
            direction_flag = direction
        rows.append(_row(n, rep, name, p_value, p_holm, direction_flag, hit, expected))
    return rows


def run_h4_extension(n_sim=1000):
    """n=400·500·600에서 H4와 거짓양성 2개만 1,000회. 본 시뮬레이션 파일은 행을 추가한다."""
    from common import SURVEY_NOTE, table_dir

    started = time.perf_counter()
    make_dataset = _generator()
    from survey_clean import build_survey

    rows = []
    for size in EXTRA_SIZES:
        for rep in range(1, n_sim + 1):
            raw = make_dataset(BASE_SEED + rep, size, False)
            cleaned = build_survey(raw)["stats"]
            rows.extend(evaluate_focus(cleaned, size, rep))
            if rep == 1 or rep % 100 == 0:
                print(f"추가 n={size} rep={rep}", flush=True)
    elapsed = time.perf_counter() - started
    detail_new = pd.DataFrame(rows)
    detail_path = table_dir() / "12_sim_rows.csv"
    old_detail = pd.read_csv(detail_path, encoding="utf-8-sig")
    detail_new.insert(0, "데이터", SURVEY_NOTE)
    pd.concat([old_detail, detail_new], ignore_index=True).to_csv(
        detail_path, index=False, encoding="utf-8-sig", lineterminator="\n",
    )
    summary_new = summarize(detail_new)
    summary_new.insert(0, "데이터", SURVEY_NOTE)
    summary_new["추가실행"] = 1
    summary_path = table_dir() / "12_sim_summary.csv"
    old_summary = pd.read_csv(summary_path, encoding="utf-8-sig")
    if "추가실행" not in old_summary.columns:
        old_summary["추가실행"] = 0
    else:
        old_summary = old_summary[old_summary["추가실행"] != 1]
    summary = pd.concat([old_summary, summary_new], ignore_index=True)
    summary.to_csv(summary_path, index=False, encoding="utf-8-sig", lineterminator="\n")
    text = h4_conclusion(summary)
    note = pd.DataFrame([{
        "데이터": SURVEY_NOTE,
        "문장": text["sentence"],
        "초": round(elapsed, 1),
    }])
    note.to_csv(table_dir() / "12_h4_extension.csv", index=False, encoding="utf-8-sig", lineterminator="\n")
    power_figure(summary, pd.concat([old_detail, detail_new], ignore_index=True))
    figures.flush_log()
    print(f"H4 추가 시뮬레이션 {elapsed:.1f}초")
    print(text["sentence"])
    return {"summary": summary, "seconds": elapsed, "conclusion": text}


def sample_size():
    z_alpha = float(stats.norm.ppf(1 - 0.05 / 2))
    z_beta = float(stats.norm.ppf(0.80))
    p1, p2 = 0.35, 0.43
    pooled = (p1 + p2) / 2
    standard = (
        z_alpha * math.sqrt(2 * pooled * (1 - pooled))
        + z_beta * math.sqrt(p1 * (1 - p1) + p2 * (1 - p2))
    )
    per_group = math.ceil(standard ** 2 / (p2 - p1) ** 2)
    rows = [{
        "p1": p1,
        "p2": p2,
        "alpha": 0.05,
        "power": 0.80,
        "그룹당": per_group,
        "기획서_그룹당": 583,
        "그룹당_일치": int(per_group == 583),
    }]
    clustered = []
    for icc, label in ((0.05, "ICC0.05"), (0.10, "ICC0.10")):
        de = 1 + (4 - 1) * icc
        needed = math.ceil(per_group * de)
        clustered.append(needed)
        rows.append({
            "p1": p1, "p2": p2, "alpha": 0.05, "power": 0.80,
            "그룹당": needed, "DE": de, "ICC": icc, "표기": label,
            "곱": per_group * de,
        })
    table = pd.DataFrame(rows)
    write_table(table, "12_ab_sample_size.csv")
    return {"per_group": per_group, "clustered": clustered, "table": table}


def run_simulation(n_sim=1000):
    started = time.perf_counter()
    make_dataset = _generator()
    from survey_clean import build_survey

    rows = []
    for size in SIZES:
        for rep in range(1, n_sim + 1):
            raw = make_dataset(BASE_SEED + rep, size, False)
            cleaned = build_survey(raw)["stats"]
            rows.extend(evaluate(cleaned, size, rep))
            if rep == 1 or rep % 100 == 0:
                print(f"n={size} rep={rep}", flush=True)
    elapsed = time.perf_counter() - started
    detail = pd.DataFrame(rows)
    write_table(detail, "12_sim_rows.csv")
    summary = summarize(detail)
    write_table(summary, "12_sim_summary.csv")
    text = conclusion(summary)
    power_figure(summary, detail)
    figures.flush_log()
    sizes = sample_size()
    print(f"시뮬레이션 {elapsed:.1f}초")
    print(text["sentence"])
    print(f"A/B 그룹당 {sizes['per_group']}, 군집 {sizes['clustered']}")
    return {"summary": summary, "conclusion": text, "seconds": elapsed, "ab": sizes, "n_sim": n_sim}


if __name__ == "__main__":
    run_simulation()
