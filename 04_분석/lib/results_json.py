"""웹페이지가 읽을 핵심 숫자. 값은 이미 저장된 표에서만 읽는다."""
import json
from datetime import datetime

import pandas as pd

from common import processed_dir, read_table, out_dir, table_dir
from simulate import conclusion


def _num(value):
    if pd.isna(value):
        return None
    if hasattr(value, "item"):
        return value.item()
    return value


def _p_mark(value):
    if pd.isna(value):
        return ""
    number = float(value)
    if number < 0.001:
        return "<.001"
    return f"{number:.3f}"


def _priority_records(frame):
    rows = []
    for _, row in frame.iterrows():
        rows.append({
            "항목": row["항목"],
            "유효 응답 수": int(row["유효 응답 수"]),
            "중요도 평균": round(float(row["중요도 평균"]), 2),
            "만족도 평균": round(float(row["만족도 평균"]), 2),
            "평균 차이": round(float(row["평균 차이"]), 2),
            "Holm 보정 p값": _num(row["Holm 보정 p값"]),
            "Holm 보정 p값_표시": _p_mark(row["Holm 보정 p값"]),
            "Kano 최빈 범주": row["Kano 최빈 범주"],
            "우선 선택률": _num(row["우선 선택률"]),
            "대표 가상 응답": row["대표 가상 응답"],
            "대표가상응답_문항": "" if pd.isna(row["대표가상응답_문항"]) else row["대표가상응답_문항"],
            "후보": row["후보"],
        })
    return rows


def _h4_payload():
    path = table_dir() / "12_h4_extension.csv"
    if not path.exists():
        return None
    frame = pd.read_csv(path, encoding="utf-8-sig")
    return {"sentence": frame.iloc[0]["문장"], "seconds": _num(frame.iloc[0]["초"])}


def _records(frame, columns):
    rows = []
    for record in frame[columns].to_dict(orient="records"):
        rows.append({key: _num(value) if not isinstance(value, str) else value for key, value in record.items()})
    return rows


def _articles_payload():
    """저장된 기사 집계 표로 results.json의 articles 키를 만든다."""
    import config

    period = read_table("11_article_period.csv")
    keyterms = read_table("11_article_keyterms.csv")
    edges = read_table("11_article_cooccur_edges.csv")
    catalog = pd.read_csv(
        config.ROOT / "03_데이터" / "corpus" / "articles.csv",
        dtype=str,
        encoding="utf-8-sig",
        usecols=["id"],
    )
    counts = {str(doc_id).strip(): 0 for doc_id in catalog["id"]}
    removed_path = processed_dir() / "review_removed_lines.csv"
    if removed_path.exists():
        removed = pd.read_csv(removed_path, encoding="utf-8-sig", usecols=["doc_id"])
        for doc_id, n in removed["doc_id"].astype(str).value_counts().items():
            if doc_id in counts:
                counts[doc_id] = int(n)
    periods = []
    seen = []
    for period_name in period["시기"]:
        if period_name in seen:
            continue
        seen.append(period_name)
        part = period[period["시기"] == period_name]
        first = part.iloc[0]
        periods.append({
            "period": period_name,
            "n_docs": int(first["기사수"]),
            "n_tokens": int(first["전체단어수"]),
            "top": [
                {
                    "word": row["단어"],
                    "per_1000": float(row["천단어당"]),
                    "n_docs": int(row["언급기사수"]),
                    "count": int(row["출현횟수"]),
                }
                for _, row in part.iterrows()
            ],
        })
    threshold = int(edges["기준_문장수"].iloc[0])
    return {
        "list_checked_on": "2026-11-24",
        "body_collected_on": "2026-12-18",
        "removed_lines": counts,
        "periods": periods,
        "keyterms": [
            {
                "word": row["단어"],
                "period": row["시기"],
                "per_1000": float(row["천단어당"]),
                "n_docs": int(row["언급기사수"]),
            }
            for _, row in keyterms.iterrows()
        ],
        "cooccurrence": {
            "unit": "sentence",
            "min_sentences": threshold,
            "edges": int(len(edges)),
            "top_n": 30,
        },
    }


def _corr_satisfaction_payload():
    table = read_table("09_corr_satisfaction.csv")
    ranked = table.assign(_abs=table["ρ"].abs()).sort_values(
        ["_abs", "문항 A", "문항 B"], ascending=[False, True, True]
    ).head(5)
    top = []
    for _, row in ranked.iterrows():
        top.append({
            "a": row["문항 A"],
            "b": row["문항 B"],
            "name_a": row["짧은 이름 A"],
            "name_b": row["짧은 이름 B"],
            "n": int(row["유효 n"]),
            "rho": float(row["ρ"]),
            "p_holm": float(row["Holm p"]),
        })
    return {
        "n_pairs": int(len(table)),
        "n_holm_sig": int((table["유의"] == "예").sum()),
        "top_abs_rho": top,
    }


def _corr_outcomes_payload():
    table = read_table("09b_corr_outcomes.csv")
    pairs = []
    for _, row in table.iterrows():
        pairs.append({
            "a": row["문항 A"],
            "b": row["문항 B"],
            "name_a": row["짧은 이름 A"],
            "name_b": row["짧은 이름 B"],
            "n": int(row["유효 n"]),
            "rho": float(row["ρ"]),
            "p": float(row["p"]),
            "p_holm": float(row["Holm p"]),
            "sig": row["유의"] == "예",
        })
    return {"pairs": pairs}


def build_results():
    exclusion = read_table("01_exclusion.csv")
    h1 = read_table("03_h1_gap.csv")
    ipa = read_table("04_ipa.csv")
    groups = read_table("05_h2_h6.csv")
    kano = read_table("06_kano.csv")
    h7 = read_table("07_h7.csv")
    h8 = read_table("08_h8_test.csv")
    priority = read_table("10_priority_table.csv")
    tf = read_table("10_tf_T1.csv")
    tfidf = read_table("11_posting_tfidf.csv")
    summary = read_table("12_sim_summary.csv")
    ab = read_table("12_ab_sample_size.csv")
    text = conclusion(summary)

    hypotheses = []
    for name, part in groups.groupby("가설", sort=False):
        row = part.iloc[0]
        hypotheses.append({
            "id": name,
            "test": row["검정"],
            "statistic": _num(row["통계량"]),
            "p_holm": _num(row["p_holm"]),
            "effect": _num(row["효과"]),
            "effect_name": row["효과이름"],
            "direction": row["방향"],
            "supported": bool(row["방향"] == "맞음" and (row["p_holm"] < 0.05 or name == "H6")),
        })
    for _, row in h7[h7["묶음"] == "H7+H8"].iterrows():
        hypotheses.append({
            "id": f"{row['가설']}_{row['x']}",
            "test": "spearman",
            "p_holm": _num(row["p_holm"]),
            "effect": _num(row["rho"]),
            "effect_name": "rho",
            "supported": bool(row["p_holm"] < 0.05 and row["rho"] < 0),
        })
    h8_row = h8.iloc[0]
    hypotheses.append({
        "id": "H8",
        "test": h8_row["검정"],
        "statistic": _num(h8_row["F"]),
        "p_holm": _num(h8_row["p_holm"]),
        "effect": _num(h8_row["F"]),
        "effect_name": "Wald F",
        "supported": bool(h8_row["p_holm"] < 0.05),
    })

    base = ab.dropna(subset=["기획서_그룹당"]).iloc[0]
    clustered = ab.dropna(subset=["ICC"])["그룹당"].tolist()
    h4 = _h4_payload()
    if h4 is not None:
        reached = summary[(summary["검정"] == "H4") & (summary["확인율"] >= 0.8)]
        h4["n"] = None if reached.empty else int(reached["n"].min())
    payload = {
        "data_note": "교육용 합성데이터 (실제 응답 아님)",
        "generated_at": datetime.now().astimezone().isoformat(timespec="seconds"),
        "n_raw": int(exclusion.iloc[0]["처리 전 행 수"]),
        "n_clean": int(exclusion.loc[exclusion["단계"] == "중복 제출", "처리 후 행 수"].iloc[0]),
        "h1": _records(h1, ["항목", "문항", "차이", "CI_하한", "CI_상한", "p_holm", "dz"]),
        "ipa": _records(ipa, ["항목", "중요도", "만족도", "사분면_평균기준", "사분면_3점기준", "바뀜"]),
        "hypotheses": hypotheses,
        "kano": _records(kano, ["기능", "최빈", "CS+", "CS-"]),
        "priority_table": _priority_records(priority),
        "candidate": priority.loc[priority["후보"] == "후보", "항목"].tolist(),
        "sim": {
            "n_for_80pct": {"n": text["n"], "k": text["k"], "m": text["m"]},
            "false_positive": {"rate": text["fp"], "sentence": text["sentence"]},
            "h4": h4,
        },
        "ab": {"per_group": int(base["그룹당"]), "per_group_clustered": [int(value) for value in clustered]},
        "text": {
            "top_T1": tf["단어"].tolist(),
            "posting_tfidf_P01": tfidf.loc[tfidf["비교"] == "P01", "단어"].tolist(),
        },
        "articles": _articles_payload(),
        "corr_satisfaction": _corr_satisfaction_payload(),
        "corr_outcomes": _corr_outcomes_payload(),
    }
    # h1 ci as a pair, matching the webpage sketch
    for item in payload["h1"]:
        item["label"] = item.pop("문항")
        item["gap"] = item.pop("차이")
        item["ci"] = [item.pop("CI_하한"), item.pop("CI_상한")]
    path = out_dir() / "results.json"
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"저장: {path}")
    return payload


if __name__ == "__main__":
    build_results()
