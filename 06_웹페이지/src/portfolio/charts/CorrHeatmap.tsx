import { useState } from "react"
import type { Row } from "../data"
import { formatMean, formatPLabel } from "../format"
import { DataTable } from "../ui/Bits"
import { useNarrowChart } from "./useNarrowChart"

const ORDER = ["G1", "G2", "G3", "G4", "E1", "E2", "E3", "E4", "P1", "P2", "P3", "P4", "T1", "T2", "T3", "T4"]

function heat(rho: number): string {
  const clipped = Math.max(-0.3, Math.min(0.3, rho)) / 0.3
  const mix = (from: [number, number, number], to: [number, number, number], t: number) =>
    `rgb(${from.map((value, index) => Math.round(value + (to[index] - value) * t)).join(",")})`
  if (clipped < 0) return mix([244, 246, 250], [244, 114, 48], -clipped)
  return mix([244, 246, 250], [10, 116, 255], clipped)
}

export function CorrHeatmap({ rows }: { rows: Row[] }) {
  const [tip, setTip] = useState("")
  const desktopSize = 36 + ORDER.length * 32 + 8
  const { ref: scrollRef, narrow, width: fitWidth } = useNarrowChart(desktopSize)
  const left = 36
  const top = 28
  const size = narrow ? fitWidth : desktopSize
  const cell = narrow ? (size - left - 8) / ORDER.length : 32
  const lookup = new Map(rows.map((row) => [`${row["문항 A"]}|${row["문항 B"]}`, row]))
  const pair = (a: string, b: string) => lookup.get(`${a}|${b}`) ?? lookup.get(`${b}|${a}`)
  const significant = rows.filter((row) => row.유의 === "예")

  return (
    <div className="chart">
      <div className="chart-scroll" tabIndex={0} ref={scrollRef}>
        <svg role="img" aria-label={`만족도 상관 ${rows.length}쌍`} viewBox={`0 0 ${size} ${size}`} style={narrow ? undefined : { minWidth: Math.max(size, 560) }}>
          {ORDER.map((code, index) => (
            <g key={code}>
              <text x={left + index * cell + cell / 2} y={16} textAnchor="middle" fontSize="13" fill="var(--black)">{code}</text>
              <text x={28} y={top + index * cell + cell * 0.62} textAnchor="end" fontSize="13" fill="var(--black)">{code}</text>
            </g>
          ))}
          {ORDER.map((rowCode, rowIndex) =>
            ORDER.map((colCode, colIndex) => {
              if (colIndex >= rowIndex) return null
              const row = pair(rowCode, colCode)
              if (!row) return null
              const rho = Number(row["ρ"])
              const label = `${row["문항 A"]} ${row["짧은 이름 A"]} × ${row["문항 B"]} ${row["짧은 이름 B"]}, ρ ${formatMean(rho)}, n ${row["유효 n"]}, 보정 p ${formatPLabel(Number(row["Holm p"]))}`
              const x = left + colIndex * cell
              const y = top + rowIndex * cell
              return (
                <rect
                  key={`${rowCode}${colCode}`}
                  x={x}
                  y={y}
                  width={cell - 2}
                  height={cell - 2}
                  fill={heat(rho)}
                  stroke={row.유의 === "예" ? "var(--black)" : "none"}
                  strokeWidth={row.유의 === "예" ? 2 : 0}
                  onMouseEnter={() => setTip(label)}
                  onMouseLeave={() => setTip("")}
                >
                  <title>{label}</title>
                </rect>
              )
            }),
          )}
        </svg>
      </div>
      <p className="legend">눈금은 −0.3, 0, 0.3입니다. 검은 테두리는 보정 후 유의한 쌍입니다.</p>
      <p className="chart-tip">{tip}</p>
      <details>
        <summary>표로 보기</summary>
        <DataTable
          label="보정 후 유의한 만족도 상관"
          rows={significant.map((row) => ({
            짝: `${row["문항 A"]}×${row["문항 B"]}`,
            ρ: formatMean(Number(row["ρ"])),
            n: row["유효 n"],
            p: formatPLabel(Number(row["Holm p"])),
          }))}
          columns={[
            { key: "짝", label: "짝" },
            { key: "ρ", label: "ρ", align: "right" },
            { key: "n", label: "n", align: "right" },
            { key: "p", label: "보정 p" },
          ]}
        />
      </details>
    </div>
  )
}

export function OutcomeBars({ rows }: { rows: Row[] }) {
  return (
    <div className="chart">
      {rows.map((row) => {
        const rho = Number(row["ρ"])
        const width = Math.abs(rho) / 0.5 * 50
        const significant = row.유의 === "예"
        const label = `${row["짧은 이름 A"]} × ${row["짧은 이름 B"]}, ρ ${formatMean(rho)}`
        return (
          <div key={`${row["문항 A"]}${row["문항 B"]}`} className="outcome-row" tabIndex={0} role="group" aria-label={label}>
            <div className="outcome-name">
              <span>{row["짧은 이름 A"]}</span>
              <span>× {row["짧은 이름 B"]}</span>
            </div>
            <div className="bar-track" style={{ background: "transparent" }}>
              <div style={{ position: "absolute", left: "50%", top: 0, bottom: 0, width: 1, background: "var(--black)" }} />
              <div className="bar-fill" style={{ left: rho >= 0 ? "50%" : `${50 - width}%`, width: `${width}%`, background: rho >= 0 ? "var(--div-pos)" : "var(--div-neg)" }} />
            </div>
            <div>
              {formatMean(rho)}
              {significant ? null : <span className="ns">n.s.</span>}
            </div>
          </div>
        )
      })}
    </div>
  )
}
