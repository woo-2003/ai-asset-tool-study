import { useState } from "react"
import type { Row } from "../data"
import { asNumber, axis, simTestLabel } from "../format"
import { DataTable } from "../ui/Bits"
import { useNarrowChart } from "./useNarrowChart"

function seriesOf(rows: Row[], field: "확인율" | "거짓양성률", names: Row[]) {
  const codes = [...new Set(rows.map((row) => row.검정))]
  return codes.map((code) => ({
    name: simTestLabel(code, names),
    code,
    points: rows
      .filter((row) => row.검정 === code)
      .map((row) => ({ n: asNumber(row.n), value: asNumber(row[field]) }))
      .sort((a, b) => a.n - b.n),
  }))
}

function Panel({ title, rows, field, guide, guideLabel, names }: { title: string; rows: Row[]; field: "확인율" | "거짓양성률"; guide: number; guideLabel: string; names: Row[] }) {
  const [tip, setTip] = useState("")
  const { ref: scrollRef, narrow, width } = useNarrowChart(520)
  const series = seriesOf(rows, field, names)
  const ns = [...new Set(series.flatMap((item) => item.points.map((point) => point.n)))].sort((a, b) => a - b)
  const xMin = Math.min(...ns)
  const xMax = Math.max(...ns)
  const height = 304
  const left = 44
  const ticks = narrow ? [60, 200, 400, 600].filter((n) => n >= xMin && n <= xMax) : ns
  const xOf = (value: number) => axis(value, xMin, xMax, left, width - 28)
  const yOf = (value: number) => axis(value, 0, 1, height - 52, 16)
  const summary = `${title}. ${guideLabel} 기준선. 진회색 = H4, 회색 = 그 밖의 검정`

  return (
    <div>
      <p className="figure-title">{title}</p>
      <div className="chart-scroll" tabIndex={0} ref={scrollRef}>
        <svg role="group" aria-label={summary} viewBox={`0 0 ${width} ${height}`} style={narrow ? undefined : { minWidth: 440 }}>
          <line x1={left} x2={width - 12} y1={yOf(guide)} y2={yOf(guide)} stroke="var(--black)" strokeDasharray="4 3" />
          <text x={width - 48} y={yOf(guide) - 4} fontSize="13" fill="var(--black)">{guideLabel}</text>
          {ticks.map((n) => (
            <text key={n} x={xOf(n)} y={height - 28} textAnchor="middle" fontSize="13" fill="var(--gray-700)">{n}</text>
          ))}
          {[0, 0.5, 1].map((tick) => (
            <text key={tick} x={left - 6} y={yOf(tick) + 4} textAnchor="end" fontSize="13" fill="var(--gray-700)">{Math.round(tick * 100)}%</text>
          ))}
          <text x={(left + width - 28) / 2} y={height - 8} textAnchor="middle" fontSize="13" fill="var(--black)">응답자 수(명)</text>
          {series.map((item) => {
            const h4 = item.code === "H4" || item.code.startsWith("H4_")
            return (
              <g key={item.name}>
                <polyline fill="none" stroke={h4 ? "var(--gray-700)" : "var(--gray-400)"} strokeWidth={h4 ? 2.5 : 1.5} points={item.points.map((point) => `${xOf(point.n)},${yOf(point.value)}`).join(" ")} />
                {item.points.map((point) => {
                  const label = `${item.name}, 응답자 ${point.n}, ${title} ${(point.value * 100).toFixed(1)}%`
                  return (
                    <g key={`${item.name}-${point.n}`} tabIndex={0} role="button" aria-label={label} onMouseEnter={() => setTip(label)} onMouseLeave={() => setTip("")} onFocus={() => setTip(label)} onBlur={() => setTip("")}>
                      <circle cx={xOf(point.n)} cy={yOf(point.value)} r="8" fill="transparent" />
                      <circle cx={xOf(point.n)} cy={yOf(point.value)} r="3" fill={h4 ? "var(--gray-700)" : "var(--gray-400)"} />
                    </g>
                  )
                })}
                {h4 && item.points.length > 0 ? (
                  <text x={xOf(item.points[item.points.length - 1].n) - 6} y={yOf(item.points[item.points.length - 1].value) - 8} textAnchor="end" fontSize="13" fill="var(--black)">H4 경력별 차이</text>
                ) : null}
              </g>
            )
          })}
        </svg>
      </div>
      <p className="chart-tip">{tip}</p>
    </div>
  )
}

export function PowerCurve({ rows, names }: { rows: Row[]; names: Row[] }) {
  const found = rows.filter((row) => row.기대 === "있음")
  const missed = rows.filter((row) => row.기대 === "없음")
  return (
    <div className="chart power-grid">
      <Panel title="심어 둔 차이를 찾은 비율(확인율)" rows={found} field="확인율" guide={0.8} guideLabel="80%" names={names} />
      <Panel title="없는 차이를 있다고 한 비율(거짓 양성률)" rows={missed} field="거짓양성률" guide={0.05} guideLabel="5%" names={names} />
      <p className="legend wide">진회색은 H4 경력별 차이, 연회색은 그 밖의 검정, 점선은 기준(80%, 5%)입니다.</p>
      <details className="wide">
        <summary>표로 보기</summary>
        <DataTable
          label="시뮬레이션 확인율"
          rows={rows.map((row) => ({ 검정: simTestLabel(row.검정, names), n: row.n, 기대: row.기대, 확인율: `${(Number(row.확인율) * 100).toFixed(1)}%`, 거짓양성률: `${(Number(row.거짓양성률) * 100).toFixed(1)}%` }))}
          columns={[
            { key: "검정", label: "검정" },
            { key: "n", label: "n", align: "right" },
            { key: "기대", label: "기대" },
            { key: "확인율", label: "확인율", align: "right" },
            { key: "거짓양성률", label: "거짓양성률", align: "right" },
          ]}
        />
      </details>
    </div>
  )
}
