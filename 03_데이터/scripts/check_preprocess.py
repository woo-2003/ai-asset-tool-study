"""전처리 결과 검증.

문제행 목록은 이 파일에서만 읽는다. 값이 기대와 다르면 정제 규칙을 기대값에 맞추지 말고
실제 값을 출력한다.
"""
import pandas as pd

import config
from survey_clean import early_reason, find_duplicate_groups, item_codes, kano_codes, load_renamed_survey, load_spec


class Report:
    def __init__(self):
        self.passed = []
        self.failed = []

    def check(self, name, condition, actual):
        if condition:
            self.passed.append(name)
            print(f"통과: {name}")
        else:
            self.failed.append((name, actual))
            print(f"실패: {name}")
            print(f"  실제: {actual}")


def _blank(value):
    if value is None:
        return True
    if isinstance(value, str):
        return value.strip() == ""
    try:
        return bool(pd.isna(value))
    except TypeError:
        return False


def _stamp(value):
    return pd.Timestamp(value).floor("s")


def run_checks():
    spec = load_spec()
    report = Report()
    out = config.processed_dir()
    stats = pd.read_csv(out / "survey_clean.csv", encoding="utf-8-sig")
    excluded = pd.read_csv(out / "excluded_rows.csv", encoding="utf-8-sig", dtype=str)
    postings = pd.read_csv(out / "corpus_postings_tokens.csv", encoding="utf-8-sig")
    tf = pd.read_excel(out / "04_전처리결과.xlsx", sheet_name="TF분석용_토큰", engine="openpyxl")
    codes = item_codes(spec)

    report.check("남은 행 300", len(stats) == 300, len(stats))
    reason_counts = excluded["사유"].value_counts().to_dict()
    expected_reasons = {"동의 안 함": 3, "조건 미충족": 5, "테스트 응답": 3, "중복 제출": 4}
    report.check(
        "사유별 제외",
        reason_counts == expected_reasons and len(excluded) == 15,
        {"건수": reason_counts, "합계": len(excluded)},
    )

    answer_path = config.raw_dir() / "문제행_목록(채점용).csv"
    answer = pd.read_csv(answer_path, encoding="utf-8-sig", dtype=str)
    excluded_key = list(zip(excluded["timestamp"], excluded["사유"]))
    early_names = {"테스트 응답", "동의 안 함", "조건 미충족"}
    early_missing = []
    for record in answer.itertuples(index=False):
        if record[1] in early_names and (record[0], record[1]) not in excluded_key:
            early_missing.append((record[0], record[1]))
    report.check("정답 파일의 테스트·동의·조건 시각이 제외 목록에 있음", not early_missing, early_missing)

    frame = load_renamed_survey()
    frame["_early"] = [
        early_reason(consent, eligible, timestamp, t1_text)
        for consent, eligible, timestamp, t1_text in zip(
            frame["consent"], frame["eligible"], frame["timestamp"], frame["T1_text"]
        )
    ]
    groups = find_duplicate_groups(frame.loc[frame["_early"].isna()].copy())
    saved_times = {_stamp(value) for value in stats["timestamp"]}
    group_problems = []
    for group in groups:
        times = [_stamp(value) for value in group["timestamp"]]
        kept = [value for value in times if value in saved_times]
        if len(kept) != 1 or kept[0] != max(times):
            group_problems.append({
                "시각": group["_timestamp_raw"].tolist(),
                "남은 시각": [str(value) for value in kept],
            })
    raw_to_group = {}
    for group in groups:
        for raw_text in group["_timestamp_raw"]:
            raw_to_group[raw_text] = group
    answer_dup_problems = []
    for record in answer.itertuples(index=False):
        if record[1] != "중복 제출":
            continue
        group = raw_to_group.get(record[0])
        if group is None:
            answer_dup_problems.append(("묶음 없음", record[0]))
            continue
        times = [_stamp(value) for value in group["timestamp"]]
        kept = [value for value in times if value in saved_times]
        if len(kept) != 1:
            answer_dup_problems.append((record[0], len(kept)))
    report.check(
        "각 중복 묶음에서 정확히 1행만 남음",
        not group_problems and not answer_dup_problems and len(groups) == 4,
        {"묶음 수": len(groups), "규칙 어김": group_problems, "정답 파일": answer_dup_problems},
    )

    i_missing = {code: int(stats[f"{code}_I"].isna().sum()) for code in codes}
    report.check("중요도 결측 0", all(value == 0 for value in i_missing.values()), i_missing)
    report.check("O3 결측 0", int(stats["O3"].isna().sum()) == 0, int(stats["O3"].isna().sum()))

    def expect_group(column, options, expected, label):
        actual = stats[column].astype(str).value_counts()
        detail = {option: int(actual.get(option, 0)) for option in options}
        report.check(label, [detail[option] for option in options] == expected, detail)

    expect_group("role", spec.BASIC[1][3], [117, 91, 92], "role 인원")
    expect_group("career", spec.BASIC[2][3], [133, 93, 74], "career 인원")
    expect_group("team_size", spec.BASIC[3][3], [82, 127, 91], "team_size 인원")
    expect_group("tool_type", spec.BASIC[4][3], [139, 94, 67], "tool_type 인원")
    expect_group("asset_type", spec.BASIC[5][3], [105, 63, 76, 56], "asset_type 인원")
    agreed = int(stats["opt_consent"].astype(str).str.startswith("동의합니다").sum())
    report.check("opt_consent 동의 250", agreed == 250, agreed)

    rates = {code: float(stats[f"{code}_S"].isna().mean()) for code in codes}
    others = [rates[code] for code in codes if code != "P2"]
    report.check(
        "판단 어려움 비율은 P2가 가장 높고 약 0.11",
        rates["P2"] > max(others) and abs(rates["P2"] - 0.11) <= 0.02,
        {code: round(rates[code], 4) for code in sorted(rates, key=rates.get, reverse=True)},
    )

    means = {code: float(stats[f"{code}_G"].mean()) for code in codes}
    ranked = sorted(means, key=lambda code: (-means[code], code))
    report.check(
        "차이 평균 상위 4개",
        set(ranked[:4]) == {"E1", "T2", "P1", "G1"},
        [(code, round(means[code], 4)) for code in ranked],
    )
    report.check("E1 격차 평균 약 1.80", abs(means["E1"] - 1.80) <= 0.02, round(means["E1"], 4))
    report.check("P3 격차 평균 약 0", abs(means["P3"]) <= 0.02, round(means["P3"], 4))

    priority_n = pd.to_numeric(stats["priority_n"])
    priority_none = pd.to_numeric(stats["priority_none"])
    none_rows = priority_none == 1
    report.check(
        "체크박스",
        bool((priority_n <= 3).all()) and bool((priority_n.loc[none_rows] == 0).all()),
        {"3 초과": int((priority_n > 3).sum()), "특별히 없음인데 개수가 0이 아님": int((priority_n.loc[none_rows] != 0).sum())},
    )

    allowed = set("AOMIRQ")
    kano_actual = {}
    kano_ok = True
    for code in kano_codes(spec):
        column = stats[f"{code}_cat"]
        missing = int(column.isna().sum())
        values = set(column.dropna().astype(str).str.strip())
        kano_actual[code] = {"결측": missing, "값": sorted(values)}
        if missing != 0 or not values <= allowed:
            kano_ok = False
    report.check("Kano 결측 0, 값은 A/O/M/I/R/Q만", kano_ok, kano_actual)

    declined = stats["opt_consent"].astype(str).str.startswith("동의하지 않습니다")
    declined_ids = set(stats.loc[declined, "respondent_id"])
    gender_filled = int((~stats.loc[declined, "gender"].map(_blank)).sum())
    text_part = tf[tf["respondent_id"].isin(declined_ids)]
    text_filled = int((~text_part["text_raw"].map(_blank)).sum()) if len(text_part) else -1
    report.check(
        "선택 정보 미동의 50행의 성별·자유 의견이 빈칸",
        int(declined.sum()) == 50 and gender_filled == 0 and text_filled == 0 and len(text_part) == 150,
        {"미동의": int(declined.sum()), "성별이 채워짐": gender_filled, "글이 채워짐": text_filled, "TF행": len(text_part)},
    )

    dict_names = ["synonyms.csv", "compounds.csv", "user_words.csv", "stopwords.csv"]
    dict_missing = [name for name in dict_names if not (config.dict_dir() / name).exists()]
    blob = " ".join(postings["tokens"].fillna("").astype(str)) + " " + " ".join(
        postings["tokens_sl"].fillna("").astype(str)
    )
    report.check(
        "공고 8건, 토큰 50개 이상, http·@ 없음, 사전 4개",
        len(postings) == 8
        and bool((pd.to_numeric(postings["n_tokens"]) >= 50).all())
        and "http" not in blob.lower()
        and "@" not in blob
        and not dict_missing,
        {
            "공고": len(postings),
            "n_tokens": postings["n_tokens"].tolist(),
            "없는 사전": dict_missing,
        },
    )

    text_columns = [name for name in stats.columns if name.endswith("_text")]
    report.check("통계 파일에 자유 의견 원문 없음", not text_columns, text_columns)

    print(f"통과 {len(report.passed)} / 실패 {len(report.failed)}")
    return not report.failed


def main():
    from survey_clean import run_pipeline

    run_pipeline()
    ok = run_checks()
    if not ok:
        raise SystemExit(1)
    return 0


if __name__ == "__main__":
    main()
