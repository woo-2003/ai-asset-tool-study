import { field } from "../blocks"
import { indexCounts } from "../counts"
import { Filled, Md, useFill } from "../components/Md"
import { useData } from "../data"
import { formatMean } from "../format"
import { DataTable, FieldBlock, StatusBadge } from "../ui/Bits"
import { Band, Block, BlockTitle, SectionHead, Sheet } from "../ui/Chrome"

const SUBS = ["sub_01", "sub_02", "sub_03", "sub_04", "sub_05", "sub_06"] as const

export function Feature() {
  const data = useData()
  const fill = useFill()
  const counts = indexCounts(data)
  const short = new Map(data.names.map((row) => [row.항목, row.짧은이름]))
  const mark = (value: string) => (value === "1" ? "✓" : "—")
  const rows = data.priority
    .filter((row) => row.후보 === "후보")
    .map((row) => ({
      항목: `${row.항목} ${short.get(row.항목) ?? ""}`.trim(),
      중요도: formatMean(Number(row["중요도 평균"])),
      만족도: formatMean(Number(row["만족도 평균"])),
      차이: formatMean(Number(row["평균 차이"])),
      규칙1: mark(row.규칙1),
      규칙2: mark(row.규칙2),
      규칙3: mark(row.규칙3),
      규칙4: mark(row.규칙4),
      충족수: row.충족수,
      대표: row["대표 가상 응답"],
    }))
  return (
    <Band id="feature" tone="light">
      <Sheet>
        <SectionHead en="Feature" countLabel={`제안 ${counts.feature}개`} ko="기능 제안" statement={field("feature", "한 줄")} desc={<Md text={field("feature", "본문")} />} />
      </Sheet>
      <p className="metric-strip">
        <span className="metric-strip-inner">
          {fill(field("feature", "수치")).split(" · ").map((part) => (
            <span key={part}>{part}</span>
          ))}
        </span>
      </p>
      <Sheet>
        <div className="grid-2">
          <Block id="evidence">
            <BlockTitle>{field("evidence", "머리")}</BlockTitle>
            <Md text={field("evidence", "항목")} />
          </Block>
          <Block id="criteria">
            <BlockTitle>{field("criteria", "머리")}</BlockTitle>
            <FieldBlock label="기능 확인" text={field("criteria", "기능 확인")} />
            <FieldBlock label="무작위 비교" text={field("criteria", "무작위 비교")} />
            <FieldBlock label="함께 추적할 영향" text={field("criteria", "함께 추적할 영향")} />
            <p className="caption">
              <Filled text={field("criteria", "아래")} />
            </p>
          </Block>
        </div>
        <Block id="priority">
          <BlockTitle>{field("priority", "머리")}</BlockTitle>
          <FieldBlock label="규칙" text={field("priority", "규칙")} />
          <DataTable
            label="우선순위 규칙"
            minWidth={760}
            rows={rows}
            columns={[
              { key: "항목", label: "항목" },
              { key: "중요도", label: "중요도", align: "right" },
              { key: "만족도", label: "만족도", align: "right" },
              { key: "차이", label: "차이", align: "right" },
              { key: "규칙1", label: "①", align: "right" },
              { key: "규칙2", label: "②", align: "right" },
              { key: "규칙3", label: "③", align: "right" },
              { key: "규칙4", label: "④", align: "right" },
              { key: "충족수", label: "충족 수", align: "right" },
              { key: "대표", label: "대표 가상 응답" },
            ]}
          />
          <FieldBlock label="결과" text={field("priority", "결과")} />
          <FieldBlock label="판단 근거" text={field("priority", "판단 근거")} />
        </Block>
        <div className="cols-3 feature-grid">
          {SUBS.map((id) => (
            <Block key={id} id={id} className="feature-card">
              <StatusBadge value={field(id, "상태")} />
              <h3>
                <Filled text={field(id, "제목")} />
              </h3>
              <FieldBlock label="분석 근거" text={field(id, "분석 근거")} />
              <FieldBlock label="설계 제안" text={field(id, "설계 제안")} />
              <FieldBlock label="판단의 경계" text={field(id, "판단의 경계")} />
            </Block>
          ))}
        </div>
        <Block id="rules">
          <BlockTitle>{field("rules", "머리")}</BlockTitle>
          <Md text={field("rules", "표")} />
          <p className="caption">
            <Filled text={field("rules", "아래")} />
          </p>
        </Block>
        <Block id="impact">
          <BlockTitle>{field("impact", "머리")}</BlockTitle>
          <Md text={field("impact", "표")} />
        </Block>
      </Sheet>
    </Band>
  )
}
