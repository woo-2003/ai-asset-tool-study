import { useLayoutEffect, useRef, useState } from "react"
import type { Row } from "../data"
import { formatMean } from "../format"
import { DataTable } from "../ui/Bits"

const ORDER = ["A", "O", "M", "I", "R", "Q"] as const
const LABEL: Record<string, string> = { A: "매력적", O: "일원적", M: "당연적", I: "무관심", R: "역방향", Q: "모순" }
const COLOR: Record<string, string> = {
  A: "var(--cat-a)",
  O: "var(--cat-o)",
  M: "var(--cat-m)",
  I: "var(--cat-i)",
  R: "var(--cat-r)",
  Q: "var(--cat-q)",
}
const NAME: Record<string, string> = { K1: "부분 재생성", K2: "엔진용 내보내기", K3: "결과 비교", K4: "결과 위 팀 의견" }

function KanoSeg({
  text,
  label,
  ratio,
  color,
  onTip,
}: {
  text: string
  label: string
  ratio: number
  color: string
  onTip: (value: string) => void
}) {
  const box = useRef<HTMLDivElement>(null)
  const mark = useRef<HTMLSpanElement>(null)
  const [show, setShow] = useState(false)

  useLayoutEffect(() => {
    const node = box.current
    const span = mark.current
    if (!node || !span) return
    const fit = () => setShow(ratio >= 0.2 && span.scrollWidth <= node.clientWidth + 1)
    fit()
    const observer = new ResizeObserver(fit)
    observer.observe(node)
    return () => observer.disconnect()
  }, [ratio, text])

  return (
    <div
      ref={box}
      className="kano-seg"
      tabIndex={0}
      role="group"
      aria-label={label}
      onMouseEnter={() => onTip(label)}
      onMouseLeave={() => onTip("")}
      onFocus={() => onTip(label)}
      onBlur={() => onTip("")}
      style={{
        width: `${ratio * 100}%`,
        background: color,
        marginRight: 2,
        color: "var(--black)",
        fontSize: 13,
        fontWeight: 600,
        display: "flex",
        alignItems: "center",
        justifyContent: "center",
        minWidth: 0,
        overflow: "hidden",
        whiteSpace: "nowrap",
      }}
    >
      <span ref={mark} style={{ visibility: show ? "visible" : "hidden" }}>
        {text}
      </span>
    </div>
  )
}

export function KanoStack({ rows }: { rows: Row[] }) {
  const [tip, setTip] = useState("")
  const ordered = ["K1", "K2", "K3", "K4"].map((id) => rows.find((row) => row.기능 === id)).filter((row): row is Row => Boolean(row))
  return (
    <div className="chart">
      <div className="chart-scroll" tabIndex={0}>
        <div className="chart-min kano">
          <p className="legend kano-legend">
            {ORDER.map((key) => (
              <span key={key}>
                <span style={{ display: "inline-block", width: 12, height: 12, background: COLOR[key], marginRight: 4 }} />
                {LABEL[key]}{" "}
              </span>
            ))}
          </p>
          {ordered.map((row) => {
            const parts = ORDER.map((key) => ({ key, ratio: Number(row[`${key}_비율`]) })).filter((part) => part.ratio > 0)
            return (
              <div key={row.기능} className="bar-row kano-row">
                <div className="kano-name">
                  <strong>{NAME[row.기능] ?? row.기능}</strong> <span className="status next">{LABEL[row.최빈] ?? row.최빈}</span>
                </div>
                <div className="bar-track kano-track">
                  {parts.map((part) => {
                    const text = `${LABEL[part.key]} ${(part.ratio * 100).toFixed(0)}%`
                    const label = `${row.기능} ${NAME[row.기능]}, ${text}`
                    return <KanoSeg key={part.key} text={text} label={label} ratio={part.ratio} color={COLOR[part.key]} onTip={setTip} />
                  })}
                </div>
                <div className="kano-cs">
                  CS+ {formatMean(Number(row["CS+"]))}, CS− {formatMean(Number(row["CS-"]))}
                </div>
              </div>
            )
          })}
        </div>
      </div>
      <p className="chart-tip">{tip}</p>
      <details>
        <summary>표로 보기</summary>
        <DataTable
          label="Kano 비율"
          rows={ordered}
          columns={[
            { key: "기능", label: "기능", render: (row) => `${row.기능} ${NAME[row.기능] ?? row.기능}` },
            { key: "최빈", label: "가장 많은 유형", render: (row) => LABEL[row.최빈] ?? row.최빈 },
            ...ORDER.map((key) => ({
              key: `${key}_비율`,
              label: LABEL[key],
              align: "right" as const,
              render: (row: Row) => `${(Number(row[`${key}_비율`]) * 100).toFixed(1)}%`,
            })),
            { key: "CS+", label: "CS+", align: "right", render: (row) => formatMean(Number(row["CS+"])) },
            { key: "CS-", label: "CS−", align: "right", render: (row) => formatMean(Number(row["CS-"])) },
          ]}
        />
      </details>
    </div>
  )
}
