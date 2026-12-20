"""기획서 7장 1~9단계와 8장 우선순위표.

표의 숫자는 이 파일이 계산해서 CSV로 남긴다. 문장도 그 표를 읽어 만든다.
"""
from pathlib import Path

import numpy as np
import pandas as pd
import statsmodels.formula.api as smf

from common import add_note, flush_notes, processed_dir, write_table
import spec
import figures
import stats_tools as st

KANO_MAP = {"K1": "E1", "K2": "P1", "K3": "G2", "K4": "T4"}
KANO_ORDER = ["A", "O", "M", "I", "R", "Q"]
KANO_SHORT = {
    "K1": "칠한 부분만 다시 생성",
    "K2": "엔진용 파일로 바로 저장",
    "K3": "결과 나란히 비교",
    "K4": "위치 찍어 팀원 의견",
}
QUOTE_RULE = (
    "대표 가상 응답은 그 항목을 우선 선택한 사람의 T1·T2 valid 응답 가운데 "
    "item_keywords.csv 키워드가 들어간 것 중 가장 짧은 글이다. "
    "글자 수가 같으면 respondent_id, 그다음 문항 순이다. 앞에 [가상 응답]을 붙였다. "
    "키워드가 없으면 해당 응답 없음. "
    "한 문장은 한 항목에만 쓴다. 우선순위표 순서(충족 수 → 차이 순)대로 고르고, "
    "앞 항목이 이미 쓴 문장은 다음 항목 후보에서 뺀다."
)
# 비교 집단 문장만 두고, 문항 짧은 이름은 item_short_names.csv에서 읽는다.
_GROUP_TITLE = {
    "H2": ("T4", "팀 규모별 {name} 중요도 평균과 95% 신뢰구간"),
    "H3": ("G2", "아트와 나머지 역할의 {name} 중요도 평균과 95% 신뢰구간"),
    "H4": ("T2", "경력별 {name} 차이 평균과 95% 신뢰구간"),
    "H5": ("E1", "사용 도구별 {name} 만족도 평균과 95% 신뢰구간"),
    "H6": ("P4", "학생과 현업의 {name} 중요도 평균과 95% 신뢰구간"),
}
_NAME_TABLE = None


def _names():
    global _NAME_TABLE
    if _NAME_TABLE is None:
        path = Path(__file__).resolve().parents[1] / "item_short_names.csv"
        _NAME_TABLE = pd.read_csv(path, encoding="utf-8-sig")
    return _NAME_TABLE


def _short_name(code):
    return _names().loc[_names()["항목"] == code, "짧은이름"].iloc[0]


def _axis_label(code):
    return f"{code} {_short_name(code)}"


def _coef_label(term):
    text = str(term)
    if text.endswith("_G") and len(text) >= 4:
        code = text.split("_")[0]
        return f"{code} 격차({_short_name(code)})"
    if text.startswith("C(role)"):
        return "역할: " + text.split("T.", 1)[1].rstrip("]")
    if text.startswith("C(career)"):
        return "경력: " + text.split("T.", 1)[1].rstrip("]")
    return text


_SEED = 20261124
_OUTCOME_NAMES = {
    "O1": "지금 도구 전반 만족",
    "O2": "지금 도구 계속 쓸 의향",
    "O3": "새 도구 써 볼 의향",
}


def _group_title(hypothesis):
    code, template = _GROUP_TITLE[hypothesis]
    return template.format(name=_short_name(code))


def _keywords():
    path = Path(__file__).resolve().parents[1] / "item_keywords.csv"
    frame = pd.read_csv(path, encoding="utf-8-sig")
    return {
        row["항목"]: [word for word in str(row["키워드"]).split("|") if word]
        for _, row in frame.iterrows()
    }


def _options(code):
    for name, _question, _kind, options in spec.BASIC:
        if name == code:
            return list(options)
    raise KeyError(code)


def _area(code):
    for _title, short, items in spec.AREAS:
        for item_code, _text in items:
            if item_code == code:
                return short
    return ""


def _load():
    folder = processed_dir()
    survey = pd.read_csv(folder / "survey_clean.csv", encoding="utf-8-sig")
    log = pd.read_excel(folder / "04_전처리결과.xlsx", sheet_name="처리 기록")
    text = pd.read_excel(folder / "04_전처리결과.xlsx", sheet_name="TF분석용_토큰")
    return survey, log, text


def _fmt_num(value):
    text = f"{float(value):.2f}"
    if text == "-0.00":
        return "0.00"
    return text


def _fmt_p(value):
    if pd.isna(value):
        return ""
    if float(value) < 0.001:
        return "<.001"
    return f"{float(value):.3f}"


def _holm_phrase(value):
    shown = _fmt_p(value)
    if shown.startswith("<"):
        return f"Holm p{shown}"
    return f"Holm p={shown}"


def _p_text(p_value):
    if pd.isna(p_value):
        return "검정을 하지 않음"
    if p_value >= 0.05:
        return "이 데이터로는 확인되지 않음"
    return _holm_phrase(p_value)


def step_respondents(survey, log):
    steps = ["원본 로드", "동의 안 함", "조건 미충족", "테스트 응답", "중복 제출"]
    exclusion = log[log["단계"].isin(steps)].copy()
    exclusion = exclusion.set_index("단계").loc[steps].reset_index()
    write_table(exclusion, "01_exclusion.csv")

    rows = []
    variables = [
        ("age_band", "연령"),
        ("role", "역할"),
        ("career", "경력"),
        ("team_size", "팀"),
        ("tool_type", "도구"),
        ("asset_type", "에셋"),
    ]
    total = len(survey)
    for column, label in variables:
        for option in _options(column):
            count = int((survey[column] == option).sum())
            rows.append({
                "변수": label,
                "집단": option,
                "인원": count,
                "비율": count / total,
            })
    people = pd.DataFrame(rows)
    write_table(people, "01_respondents.csv")

    fig, ax = figures.new_fig(8, 4.2)
    ax.bar(exclusion["단계"], exclusion["처리 후 행 수"], color=figures.IMP)
    for x, value in enumerate(exclusion["처리 후 행 수"]):
        ax.text(x, value, str(int(value)), ha="center", va="bottom", fontsize=8)
    ax.set_ylabel("남은 행")
    ax.set_title("제외 규칙을 차례로 적용한 뒤 분석에 남은 응답 수")
    figures.save_fig(fig, "01_exclusion_flow", "survey")

    fig, axes = plt_subplots()
    for ax, (column, label) in zip(axes, variables):
        part = people[people["변수"] == label]
        ax.barh(part["집단"], part["인원"], color=figures.palette(len(part)))
        ax.set_title(label)
        ax.invert_yaxis()
    fig.suptitle("분석에 남은 응답자가 속한 집단별 인원")
    figures.save_fig(fig, "01_groups", "survey", rect=(0, 0.04, 1, 0.94))
    bands = _behavior_bands(survey)
    write_table(bands, "01_behavior_bands.csv")
    import matplotlib.pyplot as plt
    figures.font_name()
    fig, axes = plt.subplots(1, 3, figsize=(10.5, 4.4), dpi=150)
    for ax, title in zip(axes, ["사용 횟수", "생성 횟수", "걸린 시간"]):
        part = bands[bands["변수"] == title]
        ax.barh(part["구간"], part["비율"] * 100, color=figures.SCORE_BLUE)
        ax.set_xlim(0, 100)
        ax.invert_yaxis()
        ax.set_xlabel("비율 (%)")
        ax.set_title(f"{title}\n중앙 구간 {part['중앙구간'].iloc[0]}")
    fig.suptitle("행동 문항의 구간별 비율과 중앙 구간")
    figures.save_fig(fig, "01_behavior_bands", "survey", rect=(0, 0.04, 1, 0.90))
    kept = int(exclusion.loc[exclusion["단계"] == "중복 제출", "처리 후 행 수"].iloc[0])
    sentence = (
        f"원본 {int(exclusion.iloc[0]['처리 전 행 수'])}행에서 제외를 거친 뒤 {kept}행이 남았다. "
        "집단 비율은 01_respondents.csv, 행동 문항 구간은 01_behavior_bands.csv에 있다."
    )
    return {"exclusion": exclusion, "people": people, "bands": bands, "sentence": sentence}


def _behavior_bands(survey):
    """세 행동 문항은 평균 대신 구간별 인원·비율과 누적 50%가 되는 중앙 구간을 적는다."""
    specs = (
        ("use_count_band", "use_count", "사용 횟수"),
        ("gen_attempts_band", "gen_attempts", "생성 횟수"),
        ("adopt_min_band", "adopt_min", "걸린 시간"),
    )
    rows = []
    for column, spec_code, title in specs:
        options = spec.band_options(spec_code)
        values = pd.to_numeric(survey[column], errors="coerce").dropna()
        total = int(values.shape[0])
        counts = [int((values == index).sum()) for index in range(1, len(options) + 1)]
        median_label = ""
        running = 0
        for option, count in zip(options, counts):
            running += count
            if total and median_label == "" and running / total >= 0.5:
                median_label = option
        for index, (option, count) in enumerate(zip(options, counts), start=1):
            rows.append({
                "변수": title,
                "열": column,
                "구간": option,
                "코드": index,
                "인원": count,
                "비율": count / total if total else np.nan,
                "중앙구간": median_label,
            })
    return pd.DataFrame(rows)


def plt_subplots():
    figures.font_name()
    import matplotlib.pyplot as plt
    fig, axes = plt.subplots(2, 3, figsize=(8, 7.2), dpi=150)
    return fig, axes.ravel()


def _describe_items(survey):
    rows = []
    n = len(survey)
    for code, text in spec.ALL_ITEMS:
        for kind, column in (("중요도", f"{code}_I"), ("만족도", f"{code}_S")):
            values = pd.to_numeric(survey[column], errors="coerce")
            valid = values.dropna()
            row = {
                "항목": code,
                "문항": text,
                "구분": kind,
                "평균": float(valid.mean()) if len(valid) else np.nan,
                "표준편차": float(valid.std(ddof=1)) if len(valid) > 1 else np.nan,
                "유효_n": int(valid.shape[0]),
                "판단어려움_n": int(values.isna().sum()) if kind == "만족도" else 0,
                "판단어려움_비율": (int(values.isna().sum()) / n) if kind == "만족도" else 0.0,
            }
            for score in range(1, 6):
                row[f"점수{score}_비율"] = float((valid == score).sum() / n)
            rows.append(row)
    return pd.DataFrame(rows)


def step_distribution(survey):
    desc = _describe_items(survey)
    write_table(desc, "02_item_desc.csv")
    import matplotlib.pyplot as plt
    figures.font_name()
    fig, axes = plt.subplots(1, 2, figsize=(8, 8), dpi=150, sharey=True)
    codes = [code for code, _text in spec.ALL_ITEMS]
    y = np.arange(len(codes))
    for ax, kind, colors, extra in (
        (axes[0], "중요도", figures.SCORE_BLUE, None),
        (axes[1], "만족도", figures.SCORE_GRAY, figures.DK_COLOR),
    ):
        part = desc[desc["구분"] == kind].set_index("항목").loc[codes]
        left = np.zeros(len(codes))
        for score, color in zip(range(1, 6), colors):
            width = part[f"점수{score}_비율"].to_numpy()
            ax.barh(y, width, left=left, color=color, label=str(score))
            left = left + width
        if extra is not None:
            ax.barh(y, part["판단어려움_비율"].to_numpy(), left=left, color=extra, label="판단 어려움")
        ax.set_yticks(y)
        ax.set_yticklabels([_axis_label(code) for code in codes], fontsize=8)
        ax.invert_yaxis()
        ax.set_xlim(0, 1.02)
        ax.set_xlabel("비율")
        ax.set_title(kind)
    handles, labels = axes[1].get_legend_handles_labels()
    fig.legend(handles, labels, loc="lower center", ncol=6, fontsize=8, frameon=False)
    fig.suptitle("항목별 중요도와 만족도 점수 분포")
    figures.save_fig(fig, "02_item_dist", "survey", rect=(0, 0.08, 1, 0.96))
    return {"desc": desc, "sentence": "16개 항목의 평균과 점수 비율은 02_item_desc.csv에 있다."}


def step_h1(survey):
    rows = []
    for code, text in spec.ALL_ITEMS:
        result = st.paired_t(survey[f"{code}_I"], survey[f"{code}_S"])
        rows.append({
            "항목": code,
            "문항": text,
            "n": result["n"],
            "I평균": float(pd.to_numeric(survey[f"{code}_I"], errors="coerce").mean()),
            "S평균": float(pd.to_numeric(survey[f"{code}_S"], errors="coerce").mean()),
            "차이": result["mean_diff"],
            "CI_하한": result["ci_low"],
            "CI_상한": result["ci_high"],
            "t": result["t"],
            "df": result["df"],
            "p": result["p"],
            "dz": result["dz"],
        })
    table = pd.DataFrame(rows)
    table["p_holm"] = st.holm(table["p"].to_numpy())
    table = table.sort_values(["차이", "항목"], ascending=[False, True]).reset_index(drop=True)
    write_table(table, "03_h1_gap.csv", ci_note=True)

    import matplotlib.pyplot as plt
    figures.font_name()
    fig, ax = plt.subplots(figsize=(8, 7), dpi=150)
    shown = table.iloc[::-1]
    y = np.arange(len(shown))
    colors = [figures.GAP if p < 0.05 else figures.GAP_PALE for p in shown["p_holm"]]
    ax.errorbar(
        shown["차이"], y,
        xerr=[shown["차이"] - shown["CI_하한"], shown["CI_상한"] - shown["차이"]],
        fmt="none", ecolor="#BBBBBB",
    )
    ax.scatter(shown["차이"], y, c=colors, zorder=3)
    ax.axvline(0, color="#888888", lw=0.8)
    ax.set_yticks(y)
    ax.set_yticklabels([_axis_label(code) for code in shown["항목"]], fontsize=8)
    ax.set_xlabel("중요도 - 만족도")
    ax.set_title("중요도에 비해 만족도가 낮은 항목 — 차이와 95% 신뢰구간")
    figures.save_fig(fig, "03_gap_rank", "survey")

    top = table.head(5)
    sig = table.loc[table["p_holm"] < 0.05, "항목"].tolist()
    e1 = table.loc[table["항목"] == "E1"].iloc[0]
    found = "분석이 심어 둔 E1을 찾아냈다. " if e1["p_holm"] < 0.05 and e1["차이"] > 0 else ""
    p3 = table.loc[table["항목"] == "P3"].iloc[0]
    planted = ["E1", "T2", "P1", "G1"]
    top4 = table["항목"].head(4).tolist()
    if top4 == planted:
        rank_bit = "심어 둔 네 항목(E1·T2·P1·G1)이 차이 순위 1~4위이다."
    else:
        rank_bit = (
            "심어 둔 네 항목(E1·T2·P1·G1)이 차이 순위 1~4위가 아니다. "
            f"상위 4개는 {', '.join(top4)}이다."
        )
    sig_text = ", ".join(sig) if sig else "없다"
    sentence = (
        f"{found}차이가 큰 항목부터 {', '.join(top['항목'])}. "
        f"Holm p가 0.05보다 작은 항목은 {len(sig)}개({sig_text})이다. "
        f"{len(survey)}명에서는 작은 차이도 유의해질 수 있다. "
        "그래서 기능 후보는 [13]의 네 규칙(차이 0.5점 이상 포함)으로 고른다. "
        f"{rank_bit} "
        f"P3는 {_p_text(p3['p_holm'])}."
    )
    return {"table": table, "sentence": sentence}


def _quadrant(importance, satisfaction, i_cut, s_cut):
    high_i = importance >= i_cut
    high_s = satisfaction >= s_cut
    if high_i and not high_s:
        return "집중 개선"
    if high_i and high_s:
        return "유지"
    if (not high_i) and (not high_s):
        return "낮은 우선순위"
    return "과잉"


def step_ipa(desc):
    means = []
    for code, text in spec.ALL_ITEMS:
        importance = float(desc.loc[(desc["항목"] == code) & (desc["구분"] == "중요도"), "평균"].iloc[0])
        satisfaction = float(desc.loc[(desc["항목"] == code) & (desc["구분"] == "만족도"), "평균"].iloc[0])
        means.append({"항목": code, "문항": text, "중요도": importance, "만족도": satisfaction})
    table = pd.DataFrame(means)
    i_mean, s_mean = float(table["중요도"].mean()), float(table["만족도"].mean())
    table["사분면_평균기준"] = [
        _quadrant(i, s, i_mean, s_mean) for i, s in zip(table["중요도"], table["만족도"])
    ]
    table["사분면_3점기준"] = [
        _quadrant(i, s, 3, 3) for i, s in zip(table["중요도"], table["만족도"])
    ]
    table["바뀜"] = np.where(table["사분면_평균기준"] != table["사분면_3점기준"], "바뀜", "같음")
    write_table(table, "04_ipa.csv")
    _ipa_fig(table, i_mean, s_mean, "전체 평균", "04_ipa_mean")
    _ipa_fig(table, 3, 3, "3점", "04_ipa_3pt")
    changed = table.loc[table["바뀜"] == "바뀜", "항목"].tolist()
    sentence = (
        f"기준선을 전체 평균에서 3점으로 바꾸면 사분면이 달라지는 항목은 "
        f"{', '.join(changed) if changed else '없다'}."
    )
    return {"table": table, "sentence": sentence, "cuts": (i_mean, s_mean)}


def _ipa_fig(table, i_cut, s_cut, label, name):
    import matplotlib.pyplot as plt
    figures.font_name()
    fig, ax = plt.subplots(figsize=(8, 6.6), dpi=150)
    changed = table["바뀜"] == "바뀜"
    ax.scatter(
        table.loc[~changed, "만족도"], table.loc[~changed, "중요도"],
        c=figures.IMP, label="두 기준에서 같은 칸", zorder=3,
    )
    ax.scatter(
        table.loc[changed, "만족도"], table.loc[changed, "중요도"],
        c=figures.GAP, marker="s", label="기준에 따라 칸이 바뀜", zorder=3,
    )
    names = _names().set_index("항목")
    for row in table.itertuples(index=False):
        offset = names.loc[row.항목]
        dx, dy = float(offset["dx"]), float(offset["dy"])
        props = None
        if dx or dy:
            props = {"arrowstyle": "-", "lw": 0.6, "color": "#888888"}
        ax.annotate(
            _axis_label(row.항목),
            (row.만족도, row.중요도),
            textcoords="offset points",
            xytext=(dx, dy),
            fontsize=8,
            ha="right" if dx < 0 else "left",
            va="top" if dy < 0 else "bottom",
            arrowprops=props,
            zorder=4,
        )
    ax.axvline(s_cut, color=figures.SAT, lw=0.8)
    ax.axhline(i_cut, color=figures.IMP, lw=0.8)
    ax.set_xlabel("만족도 평균")
    ax.set_ylabel("중요도 평균")
    x_min = min(float(table["만족도"].min()), float(s_cut)) - 0.28
    x_max = max(float(table["만족도"].max()), float(s_cut)) + 1.05
    y_min = min(float(table["중요도"].min()), float(i_cut)) - 0.42
    y_max = max(float(table["중요도"].max()), float(i_cut)) + 0.32
    ax.set_xlim(x_min, x_max)
    ax.set_ylim(y_min, y_max)
    x0, x1 = ax.get_xlim()
    y0, y1 = ax.get_ylim()
    pale = {"color": "#B0B0B0", "fontsize": 12, "ha": "center", "va": "center", "zorder": 1}
    ax.text(x0 + 0.28 * (s_cut - x0), y1 - 0.16 * (y1 - i_cut), "집중 개선", **pale)
    ax.text(s_cut + 0.72 * (x1 - s_cut), y1 - 0.16 * (y1 - i_cut), "유지", **pale)
    ax.text(x0 + 0.34 * (s_cut - x0), y0 + 0.20 * (i_cut - y0), "낮은 우선순위", **pale)
    ax.text(s_cut + 0.40 * (x1 - s_cut), y0 + 0.20 * (i_cut - y0), "과잉", **pale)
    if label == "전체 평균":
        title = "중요도와 만족도, 기준선은 16개 항목의 전체 평균"
    else:
        title = "중요도와 만족도, 기준선은 3점"
    ax.set_title(title)
    ax.legend(fontsize=8, loc="lower right")
    figures.save_fig(fig, name, "survey")


def _group_arrays(survey, column, outcome, labels):
    arrays = []
    for label in labels:
        values = pd.to_numeric(survey.loc[survey[column] == label, outcome], errors="coerce").dropna()
        arrays.append(values.to_numpy())
    return arrays


def _append_group_rows(bucket, hypothesis, labels, arrays, test):
    for label, values in zip(labels, arrays):
        summary = st.mean_ci(values)
        bucket.append({
            "가설": hypothesis,
            "집단": label,
            "n": summary["n"],
            "평균": summary["mean"],
            "표준편차": summary["sd"],
            "CI_하한": summary["ci_low"],
            "CI_상한": summary["ci_high"],
            "검정": test.get("name", ""),
            "통계량": test.get("stat", np.nan),
            "df": test.get("df", np.nan),
            "p": test.get("p", np.nan),
            "효과": test.get("effect", np.nan),
            "효과이름": test.get("effect_name", ""),
            "방향": test.get("direction", ""),
            "건너뜀": test.get("skip", ""),
        })


def _direction_highest(labels, arrays, target):
    means = [float(np.mean(values)) if len(values) else np.nan for values in arrays]
    target_mean = means[labels.index(target)]
    others = [value for label, value in zip(labels, means) if label != target]
    return "맞음" if target_mean > max(others) else "다름"


def step_groups(survey):
    team = _options("team_size")
    career = _options("career")
    tool = _options("tool_type")
    role = _options("role")
    art_label, rest_label = role[0], "나머지"
    student, working = career[0], "현업"
    specs = [
        ("H2", "T4_I", "team_size", team, "6명 이상", "Welch ANOVA", "최고"),
        ("H3", "G2_I", "role_pair", [art_label, rest_label], art_label, "Welch t", "더 높음"),
        ("H4", "T2_G", "career", career, career[2], "Welch ANOVA", "최고"),
        ("H5", "E1_S", "tool_type", tool, tool[2], "Welch ANOVA", "최고"),
        ("H6", "P4_I", "career_pair", [student, working], None, "Welch t", "차이 없음"),
    ]
    prepared = []
    for hypothesis, outcome, kind, labels, target, test_name, direction_rule in specs:
        if kind == "role_pair":
            art = pd.to_numeric(survey.loc[survey["role"] == role[0], outcome], errors="coerce").dropna().to_numpy()
            rest = pd.to_numeric(survey.loc[survey["role"] != role[0], outcome], errors="coerce").dropna().to_numpy()
            arrays = [art, rest]
        elif kind == "career_pair":
            left = pd.to_numeric(survey.loc[survey["career"] == career[0], outcome], errors="coerce").dropna().to_numpy()
            right = pd.to_numeric(survey.loc[survey["career"] != career[0], outcome], errors="coerce").dropna().to_numpy()
            arrays = [left, right]
        else:
            column = {"team_size": "team_size", "career": "career", "tool_type": "tool_type"}[kind]
            arrays = _group_arrays(survey, column, outcome, labels)
        small = [labels[i] for i, values in enumerate(arrays) if len(values) < 30]
        record = {
            "hypothesis": hypothesis, "outcome": outcome, "labels": labels,
            "arrays": arrays, "target": target, "test_name": test_name,
            "direction_rule": direction_rule, "small": small,
        }
        if small:
            record["test"] = {
                "name": test_name, "stat": np.nan, "df": np.nan, "p": np.nan,
                "effect": np.nan, "effect_name": "", "direction": "",
                "skip": "집단 인원 30 미만: " + ", ".join(small),
            }
            record["pairs"] = []
        elif test_name == "Welch ANOVA":
            fitted = st.welch_anova(arrays)
            pairs = st.games_howell(arrays)
            record["test"] = {
                "name": test_name, "stat": fitted["f"],
                "df": f"{fitted['df1']:.4f}, {fitted['df2']:.4f}",
                "p": fitted["p"], "effect": fitted["omega2"], "effect_name": "omega2",
                "direction": _direction_highest(labels, arrays, target), "skip": "",
            }
            record["pairs"] = pairs
        else:
            fitted = st.welch_t(arrays[0], arrays[1])
            if hypothesis == "H6":
                direction = "차이 없음은 Holm 뒤 판정"
            else:
                direction = "맞음" if fitted["mean_a"] > fitted["mean_b"] else "다름"
            record["test"] = {
                "name": test_name, "stat": fitted["t"], "df": fitted["df"],
                "p": fitted["p"], "effect": fitted["g"], "effect_name": "Hedges g",
                "direction": direction, "skip": "",
            }
            record["pairs"] = []
        prepared.append(record)

    usable = [item for item in prepared if item["test"]["skip"] == ""]
    adjusted = st.holm([item["test"]["p"] for item in usable])
    for item, p_holm in zip(usable, adjusted):
        item["test"]["p_holm"] = float(p_holm)
    for item in prepared:
        item["test"].setdefault("p_holm", np.nan)
        if item["hypothesis"] == "H6" and item["test"]["skip"] == "":
            item["test"]["direction"] = "맞음" if item["test"]["p_holm"] >= 0.05 else "다름"

    rows = []
    pair_rows = []
    for item in prepared:
        _append_group_rows(rows, item["hypothesis"], item["labels"], item["arrays"], item["test"])
        for row in rows:
            if row["가설"] == item["hypothesis"]:
                row["p_holm"] = item["test"]["p_holm"]
        for pair in item["pairs"]:
            pair_rows.append({
                "가설": item["hypothesis"],
                "집단_a": item["labels"][pair["i"]],
                "집단_b": item["labels"][pair["j"]],
                "차이": pair["diff"],
                "SE": pair["se"],
                "t": pair["t"],
                "df": pair["df"],
                "p": pair["p"],
                "CI_하한": pair["ci_low"],
                "CI_상한": pair["ci_high"],
                "보정": pair["보정"],
            })
    table = pd.DataFrame(rows)
    write_table(table, "05_h2_h6.csv", ci_note=True)
    pairs = pd.DataFrame(pair_rows)
    write_table(pairs, "05_games_howell.csv", ci_note=True)
    for item in prepared:
        _group_fig(item)
    bits = []
    for item in prepared:
        test = item["test"]
        bits.append(
            f"{item['hypothesis']} {test['name']} {_p_text(test['p_holm'])}, 방향 {test['direction'] or '없음'}"
        )
    return {"table": table, "pairs": pairs, "prepared": prepared, "sentence": " ".join(bits)}


def _group_fig(item):
    import matplotlib.pyplot as plt
    figures.font_name()
    fig, ax = plt.subplots(figsize=(8, 4.2), dpi=150)
    summaries = [st.mean_ci(values) for values in item["arrays"]]
    x = np.arange(len(summaries))
    means = np.array([row["mean"] for row in summaries])
    low = means - np.array([row["ci_low"] for row in summaries])
    high = np.array([row["ci_high"] for row in summaries]) - means
    ax.errorbar(x, means, yerr=[low, high], fmt="o", color=figures.IMP, capsize=3)
    for pos, row in enumerate(summaries):
        ax.text(pos, row["ci_high"], f"n={row['n']}", ha="center", va="bottom", fontsize=8)
    low_marks = [row["ci_low"] for row in summaries]
    high_marks = [row["ci_high"] for row in summaries]
    span = max(high_marks) - min(low_marks)
    pad = 0.08 * span if span else 0.2
    ax.set_ylim(min(low_marks) - pad, max(high_marks) + pad * 2)
    ax.set_xticks(x)
    ax.set_xticklabels(item["labels"], fontsize=8)
    ax.set_title(_group_title(item["hypothesis"]))
    ax.set_ylabel("평균")
    figures.save_fig(fig, f"05_groups_{item['hypothesis']}", "survey")


def _mode(counts):
    best = max(counts.values())
    winners = [key for key in KANO_ORDER if counts.get(key, 0) == best]
    if len(winners) == 1:
        return winners[0], ""
    return winners[0], "동점 " + ",".join(winners)


def _kano_block(frame, code):
    counts = {key: int((frame[f"{code}_cat"] == key).sum()) for key in KANO_ORDER}
    mode, tie = _mode(counts)
    coef = st.kano_coef(counts)
    row = {"기능": code, "최빈": mode, "동점": tie, "CS+": coef["cs_plus"], "CS-": coef["cs_minus"], "분모": coef["base"]}
    for key in KANO_ORDER:
        row[key] = counts[key]
        row[f"{key}_비율"] = counts[key] / len(frame) if len(frame) else np.nan
    return row


def step_kano(survey):
    rows = [_kano_block(survey, code) for code, _text in spec.KANO_FEATURES]
    table = pd.DataFrame(rows)
    write_table(table, "06_kano.csv")
    team_rows = []
    for team in _options("team_size"):
        part = survey[survey["team_size"] == team]
        row = _kano_block(part, "K4")
        row["팀"] = team
        team_rows.append(row)
    by_team = pd.DataFrame(team_rows)
    write_table(by_team, "06_kano_team.csv")

    import matplotlib.pyplot as plt
    figures.font_name()
    fig, ax = plt.subplots(figsize=(8, 4.8), dpi=150)
    y = np.arange(len(table))
    left = np.zeros(len(table))
    legend = {
        "A": "매력적 (A)", "O": "일원적 (O)", "M": "당연적 (M)",
        "I": "무관심 (I)", "R": "역방향 (R)", "Q": "모순 (Q)",
    }
    for key in KANO_ORDER:
        width = table[f"{key}_비율"].to_numpy() * 100
        ax.barh(y, width, left=left, color=figures.KANO_COLORS[key], label=legend[key])
        left = left + width
    ax.set_yticks(y)
    ax.set_yticklabels([f"{code} {KANO_SHORT[code]}" for code in table["기능"]])
    ax.set_xlim(0, 100)
    ax.set_xlabel("비율 (%)")
    ax.xaxis.set_major_formatter(plt.FuncFormatter(lambda value, _pos: f"{int(value)}%"))
    ax.legend(ncol=6, fontsize=8, loc="upper center", bbox_to_anchor=(0.5, -0.22), frameon=False)
    ax.set_title("기능별 Kano 범주가 응답에서 차지하는 비율")
    figures.save_fig(fig, "06_kano_bar", "survey", rect=(0, 0.18, 1, 1))

    fig, ax = plt.subplots(figsize=(8, 4.8), dpi=150)
    ax.scatter(table["CS-"].abs(), table["CS+"], color=figures.IMP, zorder=3)
    for _, row in table.iterrows():
        ax.annotate(
            f"{row['기능']} {KANO_SHORT[row['기능']]}",
            (abs(row["CS-"]), row["CS+"]),
            fontsize=8,
            xytext=(4, 4),
            textcoords="offset points",
        )
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axhline(0.5, color="#BBBBBB", linewidth=0.6, zorder=1)
    ax.axvline(0.5, color="#BBBBBB", linewidth=0.6, zorder=1)
    corners = (
        (0.02, 0.98, "매력적", "left", "top"),
        (0.98, 0.98, "일원적", "right", "top"),
        (0.98, 0.02, "당연적", "right", "bottom"),
        (0.02, 0.02, "무관심", "left", "bottom"),
    )
    for xpos, ypos, label, ha, va in corners:
        ax.text(xpos, ypos, label, transform=ax.transAxes, color="#888888", fontsize=9, ha=ha, va=va)
    ax.set_xlabel("|CS-|")
    ax.set_ylabel("CS+")
    ax.set_title("기능별 만족 계수와 불만 계수")
    fig.text(
        0.01,
        0.035,
        "기준선 0.5는 읽기 편의를 위한 선이며, 범주 판정은 최빈 범주 표를 따른다.",
        fontsize=8,
        color="#333333",
    )
    figures.save_fig(fig, "06_kano_coef", "survey", rect=(0, 0.08, 1, 1))
    modes = ", ".join(f"{row['기능']} {row['최빈']}" for _, row in table.iterrows())
    return {"table": table, "by_team": by_team, "sentence": f"최빈 범주는 {modes}."}


def step_h7_h8(survey):
    primary = [("H7", "E1_S", "adopt_min_band"), ("H7", "E2_S", "adopt_min_band")]
    extra = [("H7보조", "E1_S", "gen_attempts_band"), ("H7보조", "E2_S", "gen_attempts_band")]
    rows = []
    for hypothesis, left, right in primary + extra:
        result = st.spearman(survey[left], survey[right])
        rows.append({
            "가설": hypothesis,
            "x": left,
            "y": right,
            "n": result["n"],
            "rho": result["rho"],
            "p": result["p"],
            "묶음": "안" if hypothesis == "H7보조" else "H7+H8",
        })
    h7 = pd.DataFrame(rows)

    columns = ["O3", "E1_G", "E2_G", "E3_G", "E4_G", "T4_G", "role", "career"]
    used = survey[columns].dropna().copy()
    model = smf.ols(
        "O3 ~ E1_G + E2_G + E3_G + E4_G + T4_G + C(role) + C(career)",
        data=used,
    ).fit(cov_type="HC3")
    wald = model.wald_test(
        "E1_G = 0, E2_G = 0, E3_G = 0, E4_G = 0, T4_G = 0",
        use_f=True,
        scalar=True,
    )
    f_stat = float(np.squeeze(wald.statistic))
    p_value = float(np.squeeze(wald.pvalue))
    df_num = float(np.squeeze(getattr(wald, "df_num")))
    df_den = float(np.squeeze(getattr(wald, "df_denom")))
    family_p = list(h7.loc[h7["묶음"] == "H7+H8", "p"]) + [p_value]
    family_adj = st.holm(family_p)
    h7.loc[h7["묶음"] == "H7+H8", "p_holm"] = family_adj[:2]
    h7.loc[h7["묶음"] != "H7+H8", "p_holm"] = np.nan
    write_table(h7, "07_h7.csv")

    ci = model.conf_int()
    coef = pd.DataFrame({
        "항": model.params.index,
        "계수": model.params.to_numpy(),
        "표준오차": model.bse.to_numpy(),
        "t": model.tvalues.to_numpy(),
        "p": model.pvalues.to_numpy(),
        "CI_하한": ci[0].to_numpy(),
        "CI_상한": ci[1].to_numpy(),
    })
    write_table(coef, "08_h8_coef.csv", ci_note=True)
    test = pd.DataFrame([{
        "n": len(used),
        "빠진_행": len(survey) - len(used),
        "F": f_stat,
        "df1": df_num,
        "df2": df_den,
        "p": p_value,
        "p_holm": family_adj[2],
        "검정": "E1_G, E2_G, E3_G, E4_G, T4_G 계수가 모두 0이라는 결합 F (HC3 Wald)",
    }])
    write_table(test, "08_h8_test.csv")
    holm_table = pd.DataFrame([
        {"가설": "H7 E1_S·adopt_min_band", "p": family_p[0], "p_holm": family_adj[0]},
        {"가설": "H7 E2_S·adopt_min_band", "p": family_p[1], "p_holm": family_adj[1]},
        {"가설": "H8 결합 F", "p": family_p[2], "p_holm": family_adj[2]},
    ])
    write_table(holm_table, "08b_h7_h8_holm.csv")

    import matplotlib.pyplot as plt
    figures.font_name()
    fig, ax = plt.subplots(figsize=(8, 4.8), dpi=150)
    part = h7[(h7["x"] == "E1_S") & (h7["y"] == "adopt_min_band")].iloc[0]
    plot_df = survey[["E1_S", "adopt_min_band"]].apply(pd.to_numeric, errors="coerce").dropna()
    scores = [1, 2, 3, 4, 5]
    options = spec.band_options("adopt_min")
    bottoms = np.zeros(len(scores))
    for index, label in enumerate(options, start=1):
        heights = []
        for score in scores:
            group = plot_df.loc[plot_df["E1_S"] == score, "adopt_min_band"]
            heights.append(0.0 if len(group) == 0 else 100.0 * float((group == index).sum()) / len(group))
        ax.bar(
            [str(score) for score in scores], heights, bottom=bottoms,
            color=figures.SCORE_BLUE[index - 1], label=label,
        )
        bottoms = bottoms + np.array(heights)
    for index, score in enumerate(scores):
        count = int((plot_df["E1_S"] == score).sum())
        ax.text(index, 100, f"n={count}", ha="center", va="bottom", fontsize=8)
    ax.set_ylim(0, 118)
    ax.set_xlabel("E1 만족도")
    ax.set_ylabel("비율 (%)")
    ax.set_title("E1 만족도별 채택까지 걸린 시간 구간")
    ax.legend(title="걸린 시간", fontsize=7, loc="upper left", bbox_to_anchor=(1.02, 1))
    figures.save_fig(fig, "07_E1S_adopt_band", "survey", rect=(0, 0.04, 0.78, 1))

    shown = coef[coef["항"] != "Intercept"]
    fig, ax = plt.subplots(figsize=(8, 5.2), dpi=150)
    y = np.arange(len(shown))
    ax.errorbar(
        shown["계수"], y,
        xerr=[shown["계수"] - shown["CI_하한"], shown["CI_상한"] - shown["계수"]],
        fmt="o", color=figures.GAP,
    )
    ax.axvline(0, color="#888888", lw=0.8)
    ax.set_yticks(y)
    ax.set_yticklabels([_coef_label(term) for term in shown["항"]], fontsize=8)
    ax.set_title("새 도구 이용 의향을 설명하는 계수와 95% 신뢰구간")

    def _omitted(column, prefix):
        present = set(used[column].dropna().astype(str))
        named = set()
        for term in coef["항"]:
            text = str(term)
            if text.startswith(prefix) and "T." in text:
                named.add(text.split("T.", 1)[1].rstrip("]"))
        missing = sorted(present - named)
        return ", ".join(missing)

    fig.text(
        0.01, 0.02,
        f"기준: 역할={_omitted('role', 'C(role)')}, 경력={_omitted('career', 'C(career)')}",
        ha="left", va="bottom", fontsize=8,
    )
    figures.save_fig(fig, "08_coef", "survey", rect=(0, 0.08, 1, 1))

    e1 = h7[(h7["x"] == "E1_S") & (h7["y"] == "adopt_min_band")].iloc[0]
    e1_text = _p_text(e1["p_holm"])
    if e1["p_holm"] < 0.05 and e1["rho"] < 0:
        e1_text = f"음의 상관이 확인됨 (ρ={_fmt_num(e1['rho'])}, {_holm_phrase(e1['p_holm'])})"
    sentence = (
        f"H7 E1_S와 채택 시간 구간은 {e1_text}. "
        f"H8 결합 검정은 {_p_text(family_adj[2])}. 결측을 뺀 n={len(used)}."
    )
    return {
        "h7": h7, "coef": coef, "test": test, "holm": holm_table, "sentence": sentence,
    }


def _quote(text_frame, survey, code, keywords, used):
    chosen = set(survey.loc[survey[f"priority_{code}"] == 1, "respondent_id"])
    pool = text_frame[
        text_frame["question"].isin(["T1", "T2"])
        & (text_frame["status"] == "valid")
        & (text_frame["respondent_id"].isin(chosen))
    ].copy()
    words = keywords.get(code, [])

    def hits(text):
        raw = str(text)
        return any(word in raw for word in words) and raw not in used

    if not pool.empty:
        pool = pool[pool["text_raw"].map(hits)]
    if pool.empty:
        return "해당 응답 없음", ""
    pool["글자수"] = pool["text_raw"].astype(str).str.len()
    pool = pool.sort_values(["글자수", "respondent_id", "question"], kind="mergesort")
    picked = pool.iloc[0]
    raw = str(picked["text_raw"])
    used.add(raw)
    return "[가상 응답] " + raw, str(picked["question"])


def step_priority(survey, text_frame, h1, kano):
    n = len(survey)
    rates = []
    for code, text in spec.ALL_ITEMS:
        count = int(survey[f"priority_{code}"].sum())
        rates.append({"항목": code, "문항": text, "선택_수": count, "선택률": count / n})
    table = pd.DataFrame(rates)
    table["순위"] = table["선택률"].rank(ascending=False, method="min").astype(int)
    write_table(table, "09_priority.csv")

    role_rows = []
    for role in _options("role"):
        part = survey[survey["role"] == role]
        for code, _text in spec.ALL_ITEMS:
            count = int(part[f"priority_{code}"].sum())
            role_rows.append({
                "역할": role,
                "항목": code,
                "인원": len(part),
                "선택_수": count,
                "선택률": count / len(part) if len(part) else np.nan,
            })
    by_role = pd.DataFrame(role_rows)
    write_table(by_role, "09_priority_role.csv")

    import matplotlib.pyplot as plt
    figures.font_name()
    shown = table.sort_values("선택률", ascending=True)
    fig, ax = plt.subplots(figsize=(8, 7.2), dpi=150)
    ax.barh([_axis_label(code) for code in shown["항목"]], shown["선택률"], color=figures.IMP)
    ax.set_xlabel(f"선택률 (분모 {n}, 특별히 없음 포함)")
    ax.set_title("응답자가 먼저 고치라고 고른 항목의 선택률")
    ax.tick_params(axis="y", labelsize=8)
    figures.save_fig(fig, "09_priority", "survey")

    gap = h1.set_index("항목")
    mode = kano.set_index("기능")
    mapped = {item: feature for feature, item in KANO_MAP.items()}
    keywords = _keywords()
    add_note("item_keywords.csv", "키워드는 문항 문구에서 뽑음(Claude 초안, 작성자 검토)")
    add_note("10_priority_table.csv", "작성자가 직접 작성")
    decision = []
    for row in table.itertuples(index=False):
        code = row.항목
        importance = float(gap.loc[code, "I평균"])
        satisfaction = float(gap.loc[code, "S평균"])
        diff = float(gap.loc[code, "차이"])
        p_holm = float(gap.loc[code, "p_holm"])
        rule1 = int(importance >= 4.0 and satisfaction <= 3.0)
        rule2 = int(diff >= 0.5 and p_holm < 0.05)
        feature = mapped.get(code, "")
        if feature:
            kano_mode = mode.loc[feature, "최빈"]
            rule3 = int(kano_mode in ("O", "M") and mode.loc[feature, "동점"] == "")
            rule3_text = kano_mode
        else:
            kano_mode = ""
            rule3 = 0
            rule3_text = "해당 없음"
        rule4 = int(row.순위 <= 5)
        met = rule1 + rule2 + rule3 + rule4
        decision.append({
            "항목": code,
            "문항": row.문항,
            "유효 응답 수": int(gap.loc[code, "n"]),
            "중요도 평균": importance,
            "만족도 평균": satisfaction,
            "평균 차이": diff,
            "Holm 보정 p값": p_holm,
            "Kano 최빈 범주": rule3_text,
            "우선 선택률": row.선택률,
            "기획 판단 근거": "",
            "규칙1": rule1,
            "규칙2": rule2,
            "규칙3": rule3,
            "규칙4": rule4,
            "충족수": met,
            "후보": "후보" if met >= 3 else "",
        })
    priority = pd.DataFrame(decision).sort_values(
        ["충족수", "평균 차이", "항목"], ascending=[False, False, True],
    ).reset_index(drop=True)
    used = set()
    quotes = []
    questions = []
    for code in priority["항목"]:
        quote, question = _quote(text_frame, survey, code, keywords, used)
        quotes.append(quote)
        questions.append(question)
    priority.insert(9, "대표 가상 응답", quotes)
    priority.insert(10, "대표가상응답_문항", questions)
    write_table(priority, "10_priority_table.csv", ci_note=True, extra_note=QUOTE_RULE)
    names = priority.loc[priority["후보"] == "후보", "항목"].tolist()
    sentence = f"규칙 3개 이상을 채운 후보는 {', '.join(names) if names else '없다'}."
    return {"rates": table, "by_role": by_role, "priority": priority, "sentence": sentence, "memo": QUOTE_RULE}


def _pair_table(pairs, seed_of):
    rows = []
    raw_p = []
    for number, (left, right) in enumerate(pairs, start=1):
        result = st.spearman_permutation(left[1], right[1], seed_of(number))
        rows.append({
            "문항 A": left[0],
            "문항 B": right[0],
            "짧은 이름 A": left[2],
            "짧은 이름 B": right[2],
            "유효 n": result["n"],
            "ρ": result["rho"],
            "p": result["p"],
        })
        raw_p.append(result["p"])
    table = pd.DataFrame(rows)
    table["Holm p"] = st.holm(raw_p)
    table["유의"] = np.where(table["Holm p"] < 0.05, "예", "아니요")
    return table


def step_corr_satisfaction(survey):
    """만족도 16문항의 고유 120쌍. 순열검정 시드는 20261124 + 쌍 번호."""
    from itertools import combinations

    items = []
    for code, _text in spec.ALL_ITEMS:
        items.append((code, pd.to_numeric(survey[f"{code}_S"], errors="coerce"), _short_name(code)))
    pairs = list(combinations(items, 2))
    table = _pair_table(pairs, lambda number: _SEED + number)
    write_table(table, "09_corr_satisfaction.csv")
    _corr_heatmap(table, items)
    _corr_bars(table, "09_corr_pairs", "만족도 상관 |ρ| 상위 10쌍")
    n_sig = int((table["유의"] == "예").sum())
    return {
        "table": table,
        "sentence": f"만족도 16문항의 고유 쌍 {len(table)}개 가운데 Holm 유의는 {n_sig}쌍이다.",
    }


def step_corr_outcomes(survey):
    """종합 3문항은 만족도 16문항과 다른 Holm 묶음이다."""
    from itertools import combinations

    items = [
        (code, pd.to_numeric(survey[code], errors="coerce"), _OUTCOME_NAMES[code])
        for code in ("O1", "O2", "O3")
    ]
    pairs = list(combinations(items, 2))
    table = _pair_table(pairs, lambda number: _SEED + 1000 + number)
    write_table(table, "09b_corr_outcomes.csv")
    _corr_bars(table, "09b_corr_outcomes", "종합 3문항 상관")
    return {"table": table, "sentence": _outcome_sentence(table)}


def _outcome_sentence(table):
    bits = []
    for _, row in table.iterrows():
        direction = "같이 높음" if row["ρ"] > 0 else "반대"
        judge = "Holm 유의" if row["유의"] == "예" else "Holm 유의 아님"
        bits.append(
            f"{row['문항 A']}·{row['문항 B']} {direction}, {judge}, "
            f"ρ={_fmt_num(row['ρ'])}, {_holm_phrase(row['Holm p'])}, n={int(row['유효 n'])}"
        )
    text = "종합 3쌍: " + ". ".join(bits) + "."
    pair = table[(table["문항 A"] == "O1") & (table["문항 B"] == "O3")]
    if len(pair) and float(pair.iloc[0]["ρ"]) < 0 and pair.iloc[0]["유의"] == "예":
        text += (
            " 지금 도구에 만족할수록 새 도구 의향이 조금 낮다. "
            "[10] H8에 심어 둔 '편집·협업 격차가 클수록 새 도구 의향이 높다'와 같은 방향이다."
        )
    return text


def _matrix_from_pairs(table, codes):
    index = {code: pos for pos, code in enumerate(codes)}
    size = len(codes)
    matrix = np.eye(size)
    stars = np.zeros((size, size), dtype=bool)
    for _, row in table.iterrows():
        i = index[row["문항 A"]]
        j = index[row["문항 B"]]
        matrix[i, j] = matrix[j, i] = row["ρ"]
        if row["유의"] == "예":
            stars[i, j] = stars[j, i] = True
    return matrix, stars


def _corr_heatmap(table, items):
    import matplotlib.pyplot as plt
    from matplotlib.colors import LinearSegmentedColormap

    figures.font_name()
    codes = [item[0] for item in items]
    matrix, stars = _matrix_from_pairs(table, codes)
    cmap = LinearSegmentedColormap.from_list("rho", ["#2166AC", "#F7F7F7", "#B2182B"])
    fig, ax = plt.subplots(figsize=(9.2, 8.2), dpi=150)
    image = ax.imshow(matrix, cmap=cmap, vmin=-1, vmax=1)
    labels = [_axis_label(code) for code in codes]
    ax.set_xticks(range(len(codes)))
    ax.set_yticks(range(len(codes)))
    ax.set_xticklabels(labels, rotation=90, fontsize=7)
    ax.set_yticklabels(labels, fontsize=7)
    for i in range(len(codes)):
        for j in range(len(codes)):
            if i == j or not stars[i, j]:
                continue
            ax.text(j, i, "*", ha="center", va="center", color="#1C2833", fontsize=11)
    fig.colorbar(image, ax=ax, fraction=0.046, pad=0.04)
    ax.set_title("만족도 16문항 Spearman 상관. 별은 Holm 유의")
    figures.save_fig(fig, "09_corr_heatmap", "survey", rect=(0, 0.02, 1, 0.98))


def _corr_bars(table, name, title):
    import matplotlib.pyplot as plt

    figures.font_name()
    shown = table.assign(_abs=table["ρ"].abs()).sort_values(
        ["_abs", "문항 A", "문항 B"], ascending=[False, True, True]
    ).head(10)
    shown = shown.iloc[::-1]
    labels = [f"{row['짧은 이름 A']} · {row['짧은 이름 B']}" for _, row in shown.iterrows()]
    fig, ax = plt.subplots(figsize=(8, 5.2), dpi=150)
    colors = [figures.GAP if value >= 0 else figures.IMP for value in shown["ρ"]]
    ax.barh(labels, shown["ρ"], color=colors)
    ax.axvline(0, color="#888888", lw=0.8)
    ax.set_xlabel("Spearman ρ")
    ax.set_title(title)
    figures.save_fig(fig, name, "survey")


def run_survey():
    survey, log, text = _load()
    first = step_respondents(survey, log)
    second = step_distribution(survey)
    third = step_h1(survey)
    fourth = step_ipa(second["desc"])
    fifth = step_groups(survey)
    sixth = step_kano(survey)
    corr = step_corr_satisfaction(survey)
    outcomes = step_corr_outcomes(survey)
    seventh = step_h7_h8(survey)
    ninth = step_priority(survey, text, third["table"], sixth["table"])
    sentences = {
        "1": first["sentence"],
        "2": second["sentence"],
        "3": third["sentence"],
        "4": fourth["sentence"],
        "5": fifth["sentence"],
        "6": sixth["sentence"],
        "8": corr["sentence"],
        "8b": outcomes["sentence"],
        "7": seventh["sentence"],
        "9": ninth["sentence"],
        "memo": ninth["memo"],
    }
    print("\n".join(f"{key}. {value}" for key, value in sentences.items()))
    figures.flush_log()
    flush_notes()
    return {
        "survey": survey,
        "sentences": sentences,
        "h1": third["table"],
        "ipa": fourth["table"],
        "groups": fifth["table"],
        "kano": sixth["table"],
        "h7": seventh["h7"],
        "h8": seventh["test"],
        "holm": seventh["holm"],
        "priority": ninth["priority"],
    }


if __name__ == "__main__":
    run_survey()
