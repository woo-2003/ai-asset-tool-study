import { useState } from "react"
import type { H1Item, Row } from "../data"
import { candidateLegend, markColor, PROTOTYPED } from "../config"
import { formatMean, formatPLabel } from "../format"

export function GapBars({
  items,
  names = [],
  candidates = [],
  limit,
  showCi = true,
  tone = "light",
}: {
  items: H1Item[]
  names?: Row[]
  candidates?: string[]
  limit?: number
  showCi?: boolean
  tone?: "light" | "dark"
}) {
  const [tip, setTip] = useState("")
  const short = new Map(names.map((row) => [row.항목, row.짧은이름]))
  const ranked = [...items].sort((a, b) => b.gap - a.gap)
  const rows = limit ? ranked.slice(0, limit) : ranked
  const high = Math.max(2, ...rows.map((item) => item.ci[1]))
  const hasOther = rows.some((item) => item.항목 !== PROTOTYPED && !candidates.includes(item.항목))
  const hasNs = rows.some((item) => item.p_holm >= 0.05)
  return (
    <div className="chart">
      {rows.map((item) => {
        const name = short.get(item.항목) ?? item.항목
        const significant = item.p_holm < 0.05
        const label = `${item.항목} ${name}, 차이 ${formatMean(item.gap)}, 95% 신뢰구간 ${formatMean(item.ci[0])}~${formatMean(item.ci[1])}, 보정 p ${formatPLabel(item.p_holm)}, ${significant ? "보정 후 유의" : "보정 후 유의하지 않음"}`
        const fill = markColor(item.항목, candidates, "bar")
        return (
          <div
            key={item.항목}
            className="gap-row"
            tabIndex={0}
            role="group"
            aria-label={label}
            onMouseEnter={() => setTip(label)}
            onMouseLeave={() => setTip("")}
            onFocus={() => setTip(label)}
            onBlur={() => setTip("")}
          >
            <div className="gap-name">
              <strong>{item.항목}</strong> {short.get(item.항목) ?? ""}
            </div>
            <div className="gap-track" aria-hidden="true">
              <div className="gap-fill" style={{ width: `${(item.gap / high) * 100}%`, background: fill }} />
              {showCi ? (
                <span
                  className="gap-ci"
                  style={{
                    left: `${(item.ci[0] / high) * 100}%`,
                    width: `${((item.ci[1] - item.ci[0]) / high) * 100}%`,
                  }}
                />
              ) : null}
            </div>
            <div className="gap-value">
              {formatMean(item.gap)}
              {significant ? null : <span className="ns">n.s.</span>}
            </div>
          </div>
        )
      })}
      <p className="legend">
        {candidateLegend(candidates, hasOther)}
        {showCi ? " 검은 선은 95% 신뢰구간(보정 전)입니다." : ""}
        {hasNs ? " n.s.는 보정 후 유의하지 않다는 뜻입니다." : ""}
      </p>
      <p className="chart-tip">{tip}</p>
      <span className="sr" data-tone={tone} />
    </div>
  )
}
