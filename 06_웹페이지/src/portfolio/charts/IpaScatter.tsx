import { useState } from "react"
import type { IpaItem, Row } from "../data"
import { candidateLegend, markColor, PROTOTYPED } from "../config"
import { axis, formatMean } from "../format"
import { DataTable, Segmented } from "../ui/Bits"
import { useNarrowChart } from "./useNarrowChart"

type Box = { x: number; y: number; w: number; h: number }

function overlaps(a: Box, b: Box): boolean {
  return a.x < b.x + b.w && a.x + a.w > b.x && a.y < b.y + b.h && a.y + a.h > b.y
}

function placedLabels(
  ipa: IpaItem[],
  short: Map<string, string>,
  offset: Map<string, { dx: number; dy: number }>,
  xOf: (value: number) => number,
  yOf: (value: number) => number,
) {
  const points = ipa.map((row) => {
    const name = short.get(row.항목) ?? row.항목
    const gap = row.중요도 - row.만족도
    return {
      code: row.항목,
      cx: xOf(row.만족도),
      cy: yOf(row.중요도),
      dx: offset.get(row.항목)?.dx ?? 0,
      dy: offset.get(row.항목)?.dy ?? 0,
      label: `${row.항목} ${name}, 중요도 ${formatMean(row.중요도)}, 만족도 ${formatMean(row.만족도)}, 차이 ${formatMean(gap)}`,
    }
  })
  const scales = [1, 0.85, 0.7, 0.55, 0.4]
  let chosen = scales[scales.length - 1]
  for (const scale of scales) {
    const boxes = points.map((row) => labelBox(row, scale))
    const hit = boxes.some(
      (box, index) =>
        boxes.some((other, otherIndex) => otherIndex !== index && overlaps(box, other)) ||
        points.some((row, pointIndex) => pointIndex !== index && overlaps(box, { x: row.cx - 8, y: row.cy - 8, w: 16, h: 16 })),
    )
    if (!hit) {
      chosen = scale
      break
    }
  }
  return points.map((row) => ({ ...row, ...labelAt(row, chosen) }))
}

function labelAt(row: { cx: number; cy: number; dx: number; dy: number; code: string }, scale: number) {
  const dx = row.dx * scale
  const dy = row.dy * scale
  const anchor = dx < 0 ? "end" : dx > 0 ? "start" : "middle"
  const x = row.cx + dx + (dx < 0 ? -6 : dx > 0 ? 6 : 0)
  const y = row.cy - dy + (dy > 0 ? -4 : dy < 0 ? 12 : 4)
  return { x, y, anchor: anchor as "start" | "end" | "middle" }
}

function labelBox(row: { cx: number; cy: number; dx: number; dy: number; code: string }, scale: number): Box {
  const place = labelAt(row, scale)
  const w = row.code.length * 8
  const h = 12
  const x = place.anchor === "end" ? place.x - w : place.anchor === "middle" ? place.x - w / 2 : place.x
  return { x, y: place.y - h, w, h }
}

const HEIGHT = 420
const LEFT = 52
const RIGHT = 16
const TOP = 28
const BOTTOM = 40

export function IpaScatter({ ipa, names, candidates = [] }: { ipa: IpaItem[]; names: Row[]; candidates?: string[] }) {
  const [mode, setMode] = useState("mean")
  const [tip, setTip] = useState("")
  const { ref: scrollRef, narrow, width: WIDTH } = useNarrowChart(640)
  const short = new Map(names.map((row) => [row.항목, row.짧은이름]))
  const offset = new Map(names.map((row) => [row.항목, { dx: Number(row.dx), dy: Number(row.dy) }]))
  const meanI = ipa.reduce((sum, row) => sum + row.중요도, 0) / ipa.length
  const meanS = ipa.reduce((sum, row) => sum + row.만족도, 0) / ipa.length
  const cutI = mode === "mean" ? meanI : 3
  const cutS = mode === "mean" ? meanS : 3
  const xMin = Math.min(...ipa.map((row) => row.만족도), cutS) - 0.25
  const xMax = Math.max(...ipa.map((row) => row.만족도), cutS) + 0.35
  const yMin = Math.min(...ipa.map((row) => row.중요도), cutI) - 0.25
  const yMax = Math.max(...ipa.map((row) => row.중요도), cutI) + 0.25
  const xOf = (value: number) => axis(value, xMin, xMax, LEFT, WIDTH - RIGHT)
  const yOf = (value: number) => axis(value, yMin, yMax, HEIGHT - BOTTOM, TOP)
  const summary = `중요도와 만족도 ${ipa.length}개. 기준 ${mode === "mean" ? "전체 평균" : "3점"} ${formatMean(cutI)}, ${formatMean(cutS)}`
  const ticks = narrow ? [1, 2, 3, 4, 5] : [1, 1.5, 2, 2.5, 3, 3.5, 4, 4.5, 5]

  return (
    <div className="chart">
      <Segmented
        label="IPA 기준"
        value={mode}
        onChange={setMode}
        options={[
          { value: "mean", label: "전체 평균" },
          { value: "three", label: "3점" },
        ]}
      />
      <div className="chart-scroll" tabIndex={0} ref={scrollRef}>
        <div className="chart-min">
      <svg role="group" aria-label={summary} viewBox={`0 0 ${WIDTH} ${HEIGHT}`}>
        <rect x={LEFT} y={TOP} width={Math.max(0, xOf(cutS) - LEFT)} height={Math.max(0, yOf(cutI) - TOP)} fill="var(--gray-100)" />
        <line x1={xOf(cutS)} y1={TOP} x2={xOf(cutS)} y2={HEIGHT - BOTTOM} stroke="var(--gray-400)" strokeDasharray="4 3" />
        <line x1={LEFT} y1={yOf(cutI)} x2={WIDTH - RIGHT} y2={yOf(cutI)} stroke="var(--gray-400)" strokeDasharray="4 3" />
        <text x={xOf(xMin) + 8} y={yOf(yMax) + 16} fontSize="13" fill="var(--gray-700)">집중 개선</text>
        <text x={xOf(xMax) - 36} y={yOf(yMax) + 16} fontSize="13" fill="var(--gray-700)">유지</text>
        <text x={xOf(xMin) + 8} y={yOf(yMin) - 8} fontSize="13" fill="var(--gray-700)">낮은 우선순위</text>
        <text x={xOf(xMax) - 28} y={yOf(yMin) - 8} fontSize="13" fill="var(--gray-700)">과잉</text>
        <text x={(LEFT + WIDTH - RIGHT) / 2} y={HEIGHT - 8} textAnchor="middle" fontSize="13" fill="var(--black)">만족도</text>
        <text x="16" y={(TOP + HEIGHT - BOTTOM) / 2} fontSize="13" textAnchor="middle" fill="var(--black)" transform={`rotate(-90 16 ${(TOP + HEIGHT - BOTTOM) / 2})`}>중요도</text>
        {ticks.filter((tick) => tick >= xMin && tick <= xMax).map((tick) => (
          <text key={`x${tick}`} x={xOf(tick)} y={HEIGHT - BOTTOM + 14} textAnchor="middle" fontSize="13" fill="var(--gray-700)">{tick}</text>
        ))}
        {ticks.filter((tick) => tick >= yMin && tick <= yMax).map((tick) => (
          <text key={`y${tick}`} x={LEFT - 6} y={yOf(tick) + 4} textAnchor="end" fontSize="13" fill="var(--gray-700)">{tick}</text>
        ))}
        {placedLabels(ipa, short, offset, xOf, yOf).map((row) => {
          const chosen = row.code === PROTOTYPED
          return (
            <g key={row.code}>
              <g tabIndex={0} role="button" aria-label={row.label} onMouseEnter={() => setTip(row.label)} onMouseLeave={() => setTip("")} onFocus={() => setTip(row.label)} onBlur={() => setTip("")}>
                <circle cx={row.cx} cy={row.cy} r="14" fill="transparent" />
                <circle cx={row.cx} cy={row.cy} r={chosen ? 6.5 : 5} fill={markColor(row.code, candidates, "dot")} stroke={chosen ? "var(--white)" : "none"} strokeWidth={chosen ? 1.5 : 0} />
              </g>
              <text x={row.x} y={row.y} textAnchor={row.anchor} fontSize="13" fill="var(--black)">{row.code}</text>
            </g>
          )
        })}
      </svg>
        </div>
      </div>
      <p className="legend">{candidateLegend(candidates)}</p>
      <p className="chart-tip">{tip}</p>
      <details>
        <summary>표로 보기</summary>
        <DataTable
          label="IPA 숫자"
          rows={ipa.map((row) => ({
            항목: row.항목,
            중요도: formatMean(row.중요도),
            만족도: formatMean(row.만족도),
            차이: formatMean(row.중요도 - row.만족도),
            사분면: mode === "mean" ? row.사분면_평균기준 : row.사분면_3점기준,
          }))}
          columns={[
            { key: "항목", label: "항목" },
            { key: "중요도", label: "중요도", align: "right" },
            { key: "만족도", label: "만족도", align: "right" },
            { key: "차이", label: "차이", align: "right" },
            { key: "사분면", label: "사분면" },
          ]}
        />
      </details>
    </div>
  )
}
