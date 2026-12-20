"""교육용 합성 이벤트 로그.

팀 200개(팀당 2~6명)를 시드 20261201로 만들고, 팀 단위로 A/B를 반씩 배정한다.
30분 안 내보내기 확률은 A 0.35, B 0.43이 되도록 사람 수를 맞춘다.
내보내기까지 생성 횟수 평균은 A 6, B 4가 되도록 맞춘다.
기능 효과를 주장하지 않음.
"""

from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone
from pathlib import Path

import numpy as np
from jsonschema import Draft202012Validator

HERE = Path(__file__).resolve().parent
OUT = HERE / "out"
SCHEMA_PATH = HERE / "events.schema.json"
DISCLAIMER = "교육용 합성데이터 — 기능 효과를 주장하지 않음"
SEED = 20261201
APP_VERSION = "0.1.0"
TARGET_RATE = {"A": 0.35, "B": 0.43}
TARGET_GEN = {"A": 6, "B": 4}
UNDO_RATIO = 0.18


def _iso(moment: datetime) -> str:
    return moment.strftime("%Y-%m-%dT%H:%M:%S.") + f"{moment.microsecond // 1000:03d}Z"


def _user_id(rng: np.random.Generator) -> str:
    alphabet = "0123456789abcdef"
    chars = rng.choice(list(alphabet), size=8)
    return "u_" + "".join(chars)


def _spread(count: int, total: int, rng: np.random.Generator) -> np.ndarray:
    base = total // count
    extra = total % count
    values = np.full(count, base, dtype=int)
    if extra:
        values[:extra] += 1
    rng.shuffle(values)
    return values


def _common(event: str, moment: datetime, person: dict, session_id: str) -> dict:
    return {
        "event": event,
        "ts": _iso(moment),
        "user_id": person["user_id"],
        "team_id": person["team_id"],
        "group": person["group"],
        "session_id": session_id,
        "app_version": APP_VERSION,
    }


def _session_events(person: dict, rng: np.random.Generator, origin: datetime) -> list[dict]:
    session_id = "s_" + person["user_id"][2:]
    moment = origin
    events = []

    def tick(seconds: float = 1) -> datetime:
        nonlocal moment
        moment = moment + timedelta(seconds=seconds)
        return moment

    events.append({**_common("session_start", tick(0), person, session_id), "asset_id": None})
    n_full = int(person["n_full"])
    n_region = int(person["n_region"])
    fail_at = int(person["fail_slot"])

    slot = 0
    for index in range(n_full):
        success = slot != fail_at
        latency = int(rng.integers(600, 1201))
        events.append({
            **_common("asset_generate", tick(1), person, session_id),
            "success": success,
            "latency_ms": latency,
            "n_variants": 3 if success else 0,
            "kind": "full",
        })
        if success:
            events.append({
                **_common("variant_select", tick(1), person, session_id),
                "variant_index": int(rng.integers(0, 3)),
                "source": "full",
            })
            events.append({
                **_common("canvas_transform", tick(1), person, session_id),
                "kind": "move",
                "dx": int(rng.integers(-8, 9)),
                "dy": int(rng.integers(-8, 9)),
                "scale": 1,
            })
        slot += 1

    for index in range(n_region):
        success = slot != fail_at
        latency = int(rng.integers(600, 1201))
        ratio = round(float(rng.uniform(0.05, 0.45)), 3)
        events.append({
            **_common("region_regenerate", tick(1), person, session_id),
            "success": success,
            "latency_ms": latency,
            "mask_ratio": ratio,
        })
        if success:
            events.append({
                **_common("variant_select", tick(1), person, session_id),
                "variant_index": int(rng.integers(0, 3)),
                "source": "region",
            })
            if index == 0:
                events.append({
                    **_common("canvas_transform", tick(1), person, session_id),
                    "kind": "scale",
                    "dx": 0,
                    "dy": 0,
                    "scale": 1.1,
                })
        slot += 1

    edits = sum(1 for item in events if item["event"] in ("variant_select", "region_regenerate", "canvas_transform"))
    n_undo = int(round(UNDO_RATIO * edits))
    depth = n_undo
    for _ in range(n_undo):
        depth -= 1
        events.append({**_common("undo", tick(1), person, session_id), "depth": depth})
    if n_undo:
        events.append({**_common("redo", tick(1), person, session_id), "depth": depth + 1})

    export_gap = 20 * 60 if person["within_30"] else 45 * 60
    export_at = origin + timedelta(seconds=export_gap)
    if export_at <= moment:
        export_at = moment + timedelta(seconds=1)
    events.append({
        **_common("asset_export", export_at, person, session_id),
        "width": 512,
        "height": 512,
    })
    return events


def build(rng: np.random.Generator) -> tuple[list[dict], dict]:
    sizes = rng.integers(2, 7, size=200)
    labels = np.array(["A"] * 100 + ["B"] * 100)
    rng.shuffle(labels)

    people: list[dict] = []
    for team_index, (size, group) in enumerate(zip(sizes, labels)):
        team_id = f"t_{team_index:04d}"
        for _ in range(int(size)):
            people.append({
                "team_id": team_id,
                "group": str(group),
                "user_id": _user_id(rng),
                "within_30": False,
                "n_full": 0,
                "n_region": 0,
                "fail_slot": -1,
            })

    truth_people = {}
    truth_within = {}
    truth_gen_sum = {}
    for group in ("A", "B"):
        members = [person for person in people if person["group"] == group]
        count = len(members)
        within_n = int(round(TARGET_RATE[group] * count))
        order = rng.permutation(count)
        for offset, index in enumerate(order):
            members[int(index)]["within_30"] = offset < within_n
        gen_total = TARGET_GEN[group] * count
        gens = _spread(count, gen_total, rng)
        for person, n_gen in zip(members, gens):
            n_gen = int(n_gen)
            if group == "A":
                person["n_full"] = n_gen
                person["n_region"] = 0
            else:
                person["n_full"] = 1
                person["n_region"] = n_gen - 1
            # 생성 시도의 일부는 실패로 남긴다. 횟수 합은 그대로다.
            if n_gen > 1 and rng.random() < 0.5:
                person["fail_slot"] = int(rng.integers(0, n_gen - 1))
        truth_people[group] = count
        truth_within[group] = within_n
        truth_gen_sum[group] = int(gen_total)

    events: list[dict] = []
    origin = datetime(2026, 12, 1, tzinfo=timezone.utc)
    for index, person in enumerate(people):
        events.extend(_session_events(person, rng, origin + timedelta(hours=index)))

    truth = {
        "데이터": DISCLAIMER,
        "시드": SEED,
        "팀수": 200,
        "목표_30분_내보내기": TARGET_RATE,
        "목표_내보내기까지_생성_평균": TARGET_GEN,
        "사람수": truth_people,
        "30분내_보낸_사람수": truth_within,
        "주지표": {
            group: truth_within[group] / truth_people[group] for group in ("A", "B")
        },
        "내보내기까지_생성_합": truth_gen_sum,
        "내보내기까지_생성_평균": {
            group: truth_gen_sum[group] / truth_people[group] for group in ("A", "B")
        },
    }
    return events, truth


def main() -> None:
    schema = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
    validator = Draft202012Validator(schema)
    rng = np.random.default_rng(SEED)
    events, truth = build(rng)
    errors = []
    for index, event in enumerate(events):
        problems = sorted(validator.iter_errors(event), key=lambda item: list(item.path))
        if problems:
            errors.append(f"{index} {event.get('event')}: {problems[0].message}")
            if len(errors) >= 5:
                break
    if errors:
        raise SystemExit("스키마 오류\n" + "\n".join(errors))

    OUT.mkdir(parents=True, exist_ok=True)
    log_path = OUT / "dummy_events.jsonl"
    with log_path.open("w", encoding="utf-8", newline="\n") as handle:
        for event in events:
            handle.write(json.dumps(event, ensure_ascii=False) + "\n")
    (OUT / "dummy_truth.json").write_text(
        json.dumps(truth, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    print(f"{DISCLAIMER}")
    print(f"이벤트 {len(events)}  사람 A {truth['사람수']['A']} B {truth['사람수']['B']}")
    print(
        f"심은 주지표 A {truth['주지표']['A']:.4f}  B {truth['주지표']['B']:.4f}"
    )


if __name__ == "__main__":
    main()
