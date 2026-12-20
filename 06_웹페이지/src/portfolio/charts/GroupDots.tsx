import { useState } from "react"
import type { Hypothesis, Row } from "../data"
import { asNumber, axis, formatMean, formatPLabel, minusSign } from "../format"
import { DataTable, Segmented } from "../ui/Bits"
import { useNarrowChart } from "./useNarrowChart"

const OPTIONS = [
  { value: "H2", label: "H2 팀 규모" },
  { value: "H3", label: "H3 역할" },
  { value: "H4", label: "H4 경력" },
  { value: "H5", label: "H5 도구 형태" },
  { value: "H6", label: "H6 학생과 현업" },
]

function effectMark(name: string): string {
  if (name === "omega2") return "ω²"
  if (name === "Hedges g") return "g"
  if (name === "rho") return "ρ"
  return name
}

export function GroupDots({ rows, hypotheses }: { rows: Row[]; hypotheses: Hypothesis[] }) {
  const [id, setId] = useState("H2")
  const [tip, setTip] = useState("")
  const { ref: scrollRef, narrow, width } = useNarrowChart(640)
  const part = rows.filter((row) => row.가설 === id)
  const lows = part.map((row) => asNumber(row.CI_하한))
  const highs = part.map((row) => asNumber(row.CI_상한))
  const yMin = Math.floor((Math.min(...lows) - 0.2) * 2) / 2
  const yMax = Math.ceil((Math.max(...highs) + 0.2) * 2) / 2
  const height = narrow ? 280 : 320
  const left = 48
  const yOf = (value: number) => axis(value, yMin, yMax, height - 56, 24)
  const hyp = hypotheses.find((row) => row.id === id)
  const statName = hyp?.test.includes("ANOVA") ? "F" : "t"
  const headline = hyp
    ? `${hyp.test} ${statName} = ${formatMean(hyp.statistic ?? hyp.effect)}, 보정 p ${formatPLabel(hyp.p_holm)}, ${effectMark(hyp.effect_name)} = ${formatMean(hyp.effect)}`
    : ""
  const ticks: number[] = []
  for (let tick = yMin; tick <= yMax + 0.001; tick += 0.5) ticks.push(Number(tick.toFixed(1)))

  return (
    <div className="chart">
      <Segmented label="집단 비교 가설" options={OPTIONS} value={id} onChange={setId} />
      <p className="legend">{headline}</p>
      <div className="chart-scroll" tabIndex={0} ref={scrollRef}>
        <div className="chart-min">
      <svg role="group" aria-label={headline || id} viewBox={`0 0 ${width} ${height}`}>
        {ticks.map((tick) => (
          <g key={tick}>
            <line x1={left} x2={width - 16} y1={yOf(tick)} y2={yOf(tick)} stroke="var(--gray-200)" />
            <text x={left - 6} y={yOf(tick) + 4} textAnchor="end" fontSize="13" fill="var(--gray-700)">{minusSign(tick.toFixed(1))}</text>
          </g>
        ))}
        {part.map((row, index) => {
          const x = left + ((index + 0.5) * (width - left - 24)) / part.length
          const label = `${id} ${row.집단}, 평균 ${formatMean(asNumber(row.평균))}, ${formatMean(asNumber(row.CI_하한))}~${formatMean(asNumber(row.CI_상한))}, n=${row.n}`
          const mean = asNumber(row.평균)
          return (
            <g key={row.집단}>
              <g tabIndex={0} role="button" aria-label={label} onMouseEnter={() => setTip(label)} onMouseLeave={() => setTip("")} onFocus={() => setTip(label)} onBlur={() => setTip("")}>
                <circle cx={x} cy={yOf(mean)} r="14" fill="transparent" />
                <line x1={x} x2={x} y1={yOf(asNumber(row.CI_하한))} y2={yOf(asNumber(row.CI_상한))} stroke="var(--black)" strokeWidth="2" />
                <line x1={x - 4} x2={x + 4} y1={yOf(asNumber(row.CI_하한))} y2={yOf(asNumber(row.CI_하한))} stroke="var(--black)" />
                <line x1={x - 4} x2={x + 4} y1={yOf(asNumber(row.CI_상한))} y2={yOf(asNumber(row.CI_상한))} stroke="var(--black)" />
                <circle cx={x} cy={yOf(mean)} r="6" fill="var(--black)" />
              </g>
              <text x={x + 10} y={yOf(mean) + 4} fontSize="13" fontWeight="700" fill="var(--black)">{formatMean(mean)}</text>
              {narrow ? null : (
                <>
                  <text x={x} y={height - 22} textAnchor="middle" fontSize="13" fill="var(--black)">{row.집단}</text>
                  <text x={x} y={height - 6} textAnchor="middle" fontSize="13" fill="var(--gray-700)">n={row.n}</text>
                </>
              )}
            </g>
          )
        })}
      </svg>
        </div>
      </div>
      {narrow ? (
        <div className="group-dot-labels" style={{ display: "grid", gridTemplateColumns: `repeat(${part.length}, minmax(0, 1fr))`, gap: 8 }}>
          {part.map((row) => (
            <p key={row.집단} className="caption" style={{ margin: 0 }}>
              <strong>{row.집단}</strong>
              <br />
              n={row.n}
            </p>
          ))}
        </div>
      ) : null}
      <p className="chart-tip">{tip}</p>
      <details>
        <summary>표로 보기</summary>
        <DataTable
          label={`${id} 집단 평균`}
          rows={part.map((row) => ({ ...row, 평균: formatMean(asNumber(row.평균)) }))}
          columns={[
            { key: "집단", label: "집단" },
            { key: "n", label: "n", align: "right" },
            { key: "평균", label: "평균", align: "right" },
          ]}
        />
      </details>
    </div>
  )
}
