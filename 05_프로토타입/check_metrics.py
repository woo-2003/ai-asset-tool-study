"""더미 로그 지표가 심어 둔 값과 맞는지, 스키마를 지키는지 확인한다.

수동으로 받아 둔 로그(out/manual_session.jsonl)가 있으면 그것도 스키마로 본다.
없으면 보류로 적고, 나머지 확인이 통과하면 종료 코드는 0이다.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

from jsonschema import Draft202012Validator

import metrics

HERE = Path(__file__).resolve().parent
TRUTH_PATH = HERE / "out" / "dummy_truth.json"
MANUAL_PATH = HERE / "out" / "manual_session.jsonl"
SCHEMA_PATH = HERE / "events.schema.json"
FORBIDDEN = ("prompt", "image", "pixels", "mask", "data_url", "email", "ip")


def _load_schema() -> Draft202012Validator:
    schema = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
    return Draft202012Validator(schema)


def _validate_file(validator: Draft202012Validator, path: Path) -> list[str]:
    problems = []
    for index, event in enumerate(metrics.load_events(path)):
        found = [key for key in FORBIDDEN if key in event]
        if found:
            problems.append(f"{path.name}:{index} 금지 필드 {found}")
        errors = sorted(validator.iter_errors(event), key=lambda item: list(item.path))
        if errors:
            problems.append(f"{path.name}:{index} {event.get('event')} {errors[0].message}")
        if len(problems) >= 8:
            break
    return problems


def main() -> None:
    passed: list[str] = []
    failed: list[str] = []
    held: list[str] = []

    def ok(name: str) -> None:
        passed.append(name)
        print(f"통과  {name}")

    def bad(name: str, detail: str) -> None:
        failed.append(name)
        print(f"실패  {name}: {detail}")

    validator = _load_schema()
    schema_errors = _validate_file(validator, metrics.EVENTS_PATH)
    if schema_errors:
        bad("더미 로그 스키마", schema_errors[0])
    else:
        ok("더미 로그 스키마")

    events = metrics.load_events(metrics.EVENTS_PATH)
    rows = metrics.person_rows(events)
    teams: dict[str, set[str]] = {}
    for row in rows:
        teams.setdefault(row["team_id"], set()).add(row["group"])
    mixed = [team for team, groups in teams.items() if len(groups) > 1]
    if mixed:
        bad("팀 단위 A/B", f"그룹이 섞인 팀 {mixed[:3]}")
    elif len(teams) != 200:
        bad("팀 단위 A/B", f"팀 수 {len(teams)}")
    else:
        ok("팀 단위 A/B")

    truth = json.loads(TRUTH_PATH.read_text(encoding="utf-8"))
    if truth.get("데이터") != metrics.DISCLAIMER:
        bad("심은 값 표시", "교육용 문장이 없음")
    else:
        ok("심은 값 표시")

    groups, boot, ratio = metrics.summarize(events)
    for group, target in (("A", 0.35), ("B", 0.43)):
        planted = float(truth["주지표"][group])
        got = float(groups[group]["주지표"])
        if abs(planted - target) > 0.03:
            bad(f"심은 주지표 {group}", f"{planted} 가 목표 {target} 에서 0.03 밖")
        elif abs(got - planted) > 0.03:
            bad(f"주지표 {group}", f"계산 {got:.4f} 심은 값 {planted:.4f}")
        else:
            ok(f"주지표 {group}")

    for group, target in (("A", 6), ("B", 4)):
        planted = float(truth["내보내기까지_생성_평균"][group])
        got = float(groups[group]["내보내기까지_생성_평균"])
        if abs(got - planted) > 0.05 or abs(planted - target) > 0.05:
            bad(f"생성 평균 {group}", f"계산 {got:.3f} 심은 값 {planted:.3f} 목표 {target}")
        else:
            ok(f"생성 평균 {group}")

    if not metrics.METRICS_PATH.exists():
        bad("metrics.csv", "파일 없음")
    else:
        text = metrics.METRICS_PATH.read_text(encoding="utf-8-sig")
        if metrics.DISCLAIMER not in text:
            bad("metrics.csv 표시", "교육용 문장이 없음")
        else:
            ok("metrics.csv 표시")

    again, boot2, ratio2 = metrics.summarize(events)
    same = (
        boot["CI95_하한"] == boot2["CI95_하한"]
        and boot["CI95_상한"] == boot2["CI95_상한"]
        and boot["관측_차이"] == boot2["관측_차이"]
        and ratio == ratio2
        and again["A"]["주지표"] == groups["A"]["주지표"]
    )
    if same:
        ok("부트스트랩 재현")
    else:
        bad("부트스트랩 재현", "두 번 계산이 다름")

    if MANUAL_PATH.exists():
        manual_errors = _validate_file(validator, MANUAL_PATH)
        if manual_errors:
            bad("수동 세션 스키마", manual_errors[0])
        elif MANUAL_PATH.stat().st_size == 0:
            bad("수동 세션 스키마", "파일이 비어 있음")
        else:
            ok("수동 세션 스키마")
    else:
        held.append("수동 세션 로그")
        print("보류  수동 세션 로그: out/manual_session.jsonl 없음")

    print(f"통과 {len(passed)} / 실패 {len(failed)} / 보류 {len(held)}")
    if failed:
        sys.exit(1)


if __name__ == "__main__":
    main()
