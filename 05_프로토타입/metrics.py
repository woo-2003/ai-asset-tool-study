"""더미 이벤트 로그로 기획서 9장 지표를 계산한다.

교육용 합성데이터 — 기능 효과를 주장하지 않음.
"""

from __future__ import annotations

import json
from collections import defaultdict
from datetime import datetime
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
EVENTS_PATH = HERE / "out" / "dummy_events.jsonl"
METRICS_PATH = HERE / "out" / "metrics.csv"
DISCLAIMER = "교육용 합성데이터 — 기능 효과를 주장하지 않음"
BOOTSTRAP_REPS = 2000
BOOTSTRAP_SEED = 20261201
WINDOW_SEC = 30 * 60
GENERATE_EVENTS = ("asset_generate", "region_regenerate")
EDIT_EVENTS = ("variant_select", "region_regenerate", "canvas_transform")


def load_events(path: Path) -> list[dict]:
    events = []
    text = path.read_text(encoding="utf-8")
    for line in text.splitlines():
        if line.strip():
            events.append(json.loads(line))
    return events


def _ts(value: str) -> datetime:
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def _people(events: list[dict]) -> dict[str, list[dict]]:
    grouped: dict[str, list[dict]] = defaultdict(list)
    for event in events:
        grouped[event["user_id"]].append(event)
    for rows in grouped.values():
        rows.sort(key=lambda item: item["ts"])
    return grouped


def person_rows(events: list[dict]) -> list[dict]:
    """사람마다 주지표에 쓰는 사실만 뽑는다. 이벤트에 없는 값은 만들지 않는다."""
    rows = []
    for user_id, items in _people(events).items():
        group = items[0]["group"]
        team_id = items[0]["team_id"]
        generates = [item for item in items if item["event"] in GENERATE_EVENTS]
        full = [item for item in items if item["event"] == "asset_generate"]
        exports = [item for item in items if item["event"] == "asset_export"]
        within = False
        gens_until_export = None
        if full and exports:
            start = _ts(full[0]["ts"])
            first_export = min(exports, key=lambda item: item["ts"])
            export_at = _ts(first_export["ts"])
            delta = (export_at - start).total_seconds()
            within = 0 <= delta <= WINDOW_SEC
            gens_until_export = sum(1 for item in generates if item["ts"] <= first_export["ts"])
        elif full and not exports:
            within = False
        failures = [item for item in generates if item.get("success") is False]
        latency = [float(item["latency_ms"]) for item in generates if "latency_ms" in item]
        rows.append({
            "user_id": user_id,
            "team_id": team_id,
            "group": group,
            "within_30": within,
            "generations": len(generates),
            "gens_until_export": gens_until_export,
            "undo": sum(1 for item in items if item["event"] == "undo"),
            "edits": sum(1 for item in items if item["event"] in EDIT_EVENTS),
            "failures": len(failures),
            "latency_sum": sum(latency),
            "latency_n": len(latency),
        })
    return rows


def _mean(values: list[float]) -> float | None:
    if not values:
        return None
    return float(sum(values) / len(values))


def group_metrics(rows: list[dict]) -> dict[str, dict]:
    out = {}
    for group in ("A", "B"):
        members = [row for row in rows if row["group"] == group]
        assigned = len(members)
        exported = sum(1 for row in members if row["within_30"])
        until = [row["gens_until_export"] for row in members if row["gens_until_export"] is not None]
        undo = sum(row["undo"] for row in members)
        edits = sum(row["edits"] for row in members)
        gens = [row["generations"] for row in members]
        failures = sum(row["failures"] for row in members)
        gen_total = sum(gens)
        latency_sum = sum(row["latency_sum"] for row in members)
        latency_n = sum(row["latency_n"] for row in members)
        out[group] = {
            "배정_사람수": assigned,
            "30분내_보낸_사람수": exported,
            "주지표": (exported / assigned) if assigned else None,
            "내보내기까지_생성_평균": _mean(until),
            "되돌리기_비율": (undo / edits) if edits else None,
            "사람당_생성_평균": _mean(gens),
            "실패율": (failures / gen_total) if gen_total else None,
            "평균_latency_ms": (latency_sum / latency_n) if latency_n else None,
        }
    return out


def bootstrap_diff(rows: list[dict], reps: int = BOOTSTRAP_REPS, seed: int = BOOTSTRAP_SEED) -> dict:
    """팀을 복원 추출해 B 주지표 − A 주지표의 95% 구간을 구한다."""
    teams: dict[str, list[dict]] = defaultdict(list)
    for row in rows:
        teams[row["team_id"]].append(row)
    team_ids = np.array(list(teams))
    rng = np.random.default_rng(seed)
    diffs = np.empty(reps, dtype=float)
    kept = 0
    draws = rng.integers(0, len(team_ids), size=(reps, len(team_ids)))
    for draw in draws:
        picked = team_ids[draw]
        a_num = a_den = b_num = b_den = 0
        for team_id in picked:
            for row in teams[team_id]:
                if row["group"] == "A":
                    a_den += 1
                    a_num += int(row["within_30"])
                else:
                    b_den += 1
                    b_num += int(row["within_30"])
        if a_den == 0 or b_den == 0:
            continue
        diffs[kept] = b_num / b_den - a_num / a_den
        kept += 1
    used = diffs[:kept]
    low, high = np.quantile(used, [0.025, 0.975])
    return {
        "차이": float(np.mean(used)) if kept else None,
        "관측_차이": None,
        "CI95_하한": float(low),
        "CI95_상한": float(high),
        "부트스트랩_횟수": int(kept),
    }


def summarize(events: list[dict]) -> tuple[dict[str, dict], dict, float | None]:
    rows = person_rows(events)
    groups = group_metrics(rows)
    boot = bootstrap_diff(rows)
    rate_a = groups["A"]["주지표"]
    rate_b = groups["B"]["주지표"]
    observed = None if rate_a is None or rate_b is None else float(rate_b - rate_a)
    boot["관측_차이"] = observed
    per_a = groups["A"]["사람당_생성_평균"]
    per_b = groups["B"]["사람당_생성_평균"]
    ratio = None if not per_a else float(per_b / per_a)
    return groups, boot, ratio


def _cell(value) -> str:
    if value is None:
        return ""
    if isinstance(value, float):
        return f"{value:.6f}"
    return str(value)


def write_metrics(path: Path, groups: dict[str, dict], boot: dict, ratio: float | None) -> None:
    caution = "멈추고 검토" if ratio is not None and ratio > 1.2 else ""
    columns = [
        "그룹", "배정_사람수", "30분내_보낸_사람수", "주지표",
        "내보내기까지_생성_평균", "되돌리기_비율", "사람당_생성_평균",
        "실패율", "평균_latency_ms", "생성횟수_BA비", "주의",
        "차이", "CI95_하한", "CI95_상한", "부트스트랩_횟수", "데이터",
    ]
    records = []
    for group in ("A", "B"):
        stats = groups[group]
        records.append({
            "그룹": group,
            "배정_사람수": stats["배정_사람수"],
            "30분내_보낸_사람수": stats["30분내_보낸_사람수"],
            "주지표": _cell(stats["주지표"]),
            "내보내기까지_생성_평균": _cell(stats["내보내기까지_생성_평균"]),
            "되돌리기_비율": _cell(stats["되돌리기_비율"]),
            "사람당_생성_평균": _cell(stats["사람당_생성_평균"]),
            "실패율": _cell(stats["실패율"]),
            "평균_latency_ms": _cell(stats["평균_latency_ms"]),
            "생성횟수_BA비": "",
            "주의": "",
            "차이": "",
            "CI95_하한": "",
            "CI95_상한": "",
            "부트스트랩_횟수": "",
            "데이터": DISCLAIMER,
        })
    records.append({
        "그룹": "B-A",
        "배정_사람수": "",
        "30분내_보낸_사람수": "",
        "주지표": "",
        "내보내기까지_생성_평균": "",
        "되돌리기_비율": "",
        "사람당_생성_평균": "",
        "실패율": "",
        "평균_latency_ms": "",
        "생성횟수_BA비": _cell(ratio),
        "주의": caution,
        "차이": _cell(boot["관측_차이"]),
        "CI95_하한": _cell(boot["CI95_하한"]),
        "CI95_상한": _cell(boot["CI95_상한"]),
        "부트스트랩_횟수": boot["부트스트랩_횟수"],
        "데이터": DISCLAIMER,
    })
    frame = pd.DataFrame(records, columns=columns)
    path.parent.mkdir(parents=True, exist_ok=True)
    frame.to_csv(path, index=False, encoding="utf-8-sig", lineterminator="\n")


def main() -> None:
    events = load_events(EVENTS_PATH)
    groups, boot, ratio = summarize(events)
    write_metrics(METRICS_PATH, groups, boot, ratio)
    print(DISCLAIMER)
    for group in ("A", "B"):
        stats = groups[group]
        print(
            f"{group} 사람 {stats['배정_사람수']}  주지표 {stats['주지표']:.4f}  "
            f"생성평균 {stats['내보내기까지_생성_평균']:.2f}"
        )
    print(
        f"B-A {boot['관측_차이']:.4f}  "
        f"95% CI {boot['CI95_하한']:.4f} ~ {boot['CI95_상한']:.4f}  "
        f"B/A {ratio:.3f}"
    )


if __name__ == "__main__":
    main()
