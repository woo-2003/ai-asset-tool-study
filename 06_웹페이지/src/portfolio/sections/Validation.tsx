import schema from "../../../../05_프로토타입/events.schema.json"
import { field } from "../blocks"
import { PowerCurve } from "../charts/PowerCurve"
import { indexCounts } from "../counts"
import { Filled, Md, useFill } from "../components/Md"
import { useData } from "../data"
import type { Row } from "../data"
import { formatMetric } from "../format"
import { Callout, DataTable, FieldBlock, Figure, MethodRow } from "../ui/Bits"
import { Band, Block, BlockTitle, SectionHead, Sheet } from "../ui/Chrome"

const COMMON = new Set(["event", "ts", "user_id", "team_id", "group", "session_id", "app_version"])

type EventSchema = { properties?: { event?: { const?: string; enum?: string[] } } }

export function eventRows() {
  return (schema.oneOf as EventSchema[]).map((branch) => {
    const event = branch.properties?.event
    const name = event?.const ?? (event?.enum ? event.enum.join(" / ") : "")
    const fields = Object.keys(branch.properties ?? {}).filter((key) => !COMMON.has(key))
    return { 이벤트: name, 필드: fields.join(", ") }
  })
}

const DASH = "—"

const METRIC_SPECS = [
  { label: "배정 인원", key: "배정_사람수", kind: "count" },
  { label: "30분 안 내보낸 사람", key: "30분내_보낸_사람수", kind: "count" },
  { label: "핵심 지표 (30분 안에 내보낸 비율)", key: "주지표", kind: "primary" },
  { label: "내보내기까지 생성(평균)", key: "내보내기까지_생성_평균", kind: "value" },
  { label: "되돌리기 비율", key: "되돌리기_비율", kind: "value" },
  { label: "사람당 생성(평균)", key: "사람당_생성_평균", kind: "perPerson" },
  { label: "실패율", key: "실패율", kind: "value" },
  { label: "평균 대기", key: "평균_latency_ms", kind: "value" },
] as const

function shownMetric(row: Row | undefined, key: string): string {
  const text = formatMetric(key, row?.[key] ?? "")
  return text === "" ? DASH : text
}

export function metricTableRows(metrics: Row[]): Row[] {
  const group = new Map(metrics.map((row) => [row.그룹, row]))
  const a = group.get("A")
  const b = group.get("B")
  const diff = group.get("B-A")
  return METRIC_SPECS.map((spec) => ({
    지표: spec.label,
    A: shownMetric(a, spec.key),
    B: shownMetric(b, spec.key),
    차이: spec.kind === "primary" ? shownMetric(diff, "차이") : spec.kind === "perPerson" ? `B/A ${shownMetric(diff, "생성횟수_BA비")}` : DASH,
    구간: spec.kind === "primary" ? `${shownMetric(diff, "CI95_하한")} ~ ${shownMetric(diff, "CI95_상한")}` : DASH,
    강조: spec.kind === "primary" ? "1" : "",
  }))
}

function metricCell(row: Row, key: string) {
  const text = row[key] ?? ""
  return row.강조 === "1" ? <strong>{text}</strong> : text
}

export function Validation() {
  const data = useData()
  const fill = useFill()
  const counts = indexCounts(data)
  const metrics = metricTableRows(data.metrics)
  return (
    <Band id="validation" tone="light">
      <Sheet>
        <SectionHead en="Validation" countLabel={`이벤트 ${counts.validation}종`} ko="검증 계획" statement={field("validation", "한 줄")} desc={<Md text={field("validation", "본문")} />} />
        <div className="grid-2">
          {(["1단계", "2단계"] as const).map((name, index) => (
            <div key={name} className="step">
              <p className="phase-no">{index + 1}</p>
              <p>{fill(field("validation", name)).split(" · ")[0]}</p>
              <p className="card-body">{fill(field("validation", name)).split(" · ").slice(1).join(", ")}</p>
            </div>
          ))}
        </div>
        <div className="cols-3">
          {(["지표 1", "지표 2", "지표 3"] as const).map((name) => {
            const [label, ...rest] = fill(field("validation", name)).split(" · ")
            return (
              <div key={name} className="news-col">
                <h3>{label}</h3>
                <p className="card-body">{rest.join(", ")}</p>
              </div>
            )
          })}
        </div>
        <div className="grid-4-8">
          <Block id="events">
            <BlockTitle>{field("events", "머리")}</BlockTitle>
            <Md text={field("events", "본문")} />
          </Block>
          <Figure title="이벤트" kind="synthetic">
            <DataTable label="이벤트 종류" minWidth={480} rows={eventRows()} columns={[{ key: "이벤트", label: "이벤트" }, { key: "필드", label: "필드" }]} />
          </Figure>
        </div>
        <Figure title="합성 사용 기록으로 계산한 지표" kind="synthetic">
          <DataTable
            label="합성 사용 기록으로 계산한 지표"
            minWidth={560}
            rows={metrics}
            columns={[
              { key: "지표", label: "지표", render: (row) => metricCell(row, "지표") },
              { key: "A", label: "A 전체 재생성", align: "right", nowrap: true, render: (row) => metricCell(row, "A") },
              { key: "B", label: "B 부분 재생성", align: "right", nowrap: true, render: (row) => metricCell(row, "B") },
              { key: "차이", label: "B−A", align: "right", nowrap: true, render: (row) => metricCell(row, "차이") },
              { key: "구간", label: "95% 신뢰구간", align: "right", nowrap: true, render: (row) => metricCell(row, "구간") },
            ]}
          />
        </Figure>
        <Block id="metrics">
          <Md text={field("metrics", "본문")} />
          <Callout>{field("metrics", "경고")}</Callout>
        </Block>
        <Block id="ab">
          <BlockTitle>{field("ab", "머리")}</BlockTitle>
          <div className="grid-4-8">
            <div>
              <p className="big-num">그룹당 {data.results.ab.per_group}명</p>
              <p className="big-num">팀 단위 {data.results.ab.per_group_clustered[0]}~{data.results.ab.per_group_clustered[1]}명</p>
            </div>
            <div>
              <FieldBlock label="결과" text={field("ab", "결과")} />
              <FieldBlock label="해석" text={field("ab", "해석")} />
            </div>
          </div>
        </Block>
        <Block id="power">
          <BlockTitle>{field("power", "머리")}</BlockTitle>
          <Md text={field("power", "설명")} />
          <Figure kind="synthetic"><PowerCurve rows={data.simRows} names={data.names} /></Figure>
          <FieldBlock label="결과" text={field("power", "결과")} />
          <FieldBlock label="해석" text={field("power", "해석")} />
          <FieldBlock label="제안" text={field("power", "제안")} />
          <MethodRow names={["시뮬레이션", "두 비율 표본 수"]} />
        </Block>
        <Block id="not_demand" className="box">
          <BlockTitle>{field("not_demand", "머리")}</BlockTitle>
          <Md text={field("not_demand", "본문")} />
          <FieldBlock label="검증에 반영" text={field("not_demand", "검증에 반영")} />
        </Block>
        <Block id="external">
          <BlockTitle>{field("external", "머리")}</BlockTitle>
          <Md text={field("external", "설명")} />
          <Md text={field("external", "항목")} />
          <p className="caption">
            <Filled text={field("external", "아래")} />
          </p>
        </Block>
      </Sheet>
    </Band>
  )
}
