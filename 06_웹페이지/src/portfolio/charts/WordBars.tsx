import { useState } from "react"
import type { Row } from "../data"
import { Segmented } from "../ui/Bits"

const OPTIONS = [
  { value: "T1", label: "T1 불편 경험" },
  { value: "T2", label: "T2 바라는 개선" },
  { value: "T3", label: "T3 유지할 점" },
]

export function WordBars({ tf, tfRole }: { tf: Record<"T1" | "T2" | "T3", Row[]>; tfRole: Row[] }) {
  const [tab, setTab] = useState<"T1" | "T2" | "T3">("T1")
  const [open, setOpen] = useState(false)
  const [word, setWord] = useState("")
  const rows = tf[tab]
  const shown = open ? rows : rows.slice(0, 15)
  const high = Math.max(...shown.map((row) => Number(row.TF)), 1)
  const picked = rows.find((row) => row.단어 === word)
  const roles = tfRole.filter((row) => row.문항 === tab && row.단어 === word)
  return (
    <div className="chart">
      <Segmented label="서술형 문항" options={OPTIONS} value={tab} onChange={(value) => { setTab(value as "T1" | "T2" | "T3"); setWord("") }} />
      <div className="word-head">
        <span>단어</span>
        <span />
        <span>빈도</span>
        <span>언급률</span>
      </div>
      {shown.map((row) => (
        <button key={row.단어} type="button" className="word-row" aria-pressed={word === row.단어} onClick={() => setWord(row.단어)}>
          <span>{row.단어}</span>
          <span className="bar-track">
            <span className="bar-fill" style={{ width: `${(Number(row.TF) / high) * 100}%`, background: word === row.단어 ? "var(--black)" : "var(--gray-700)" }} />
          </span>
          <span className="num">{row.TF}</span>
          <span className="num">{(Number(row.언급률) * 100).toFixed(1)}%</span>
        </button>
      ))}
      {rows.length > 15 ? (
        <button type="button" className="pill" onClick={() => setOpen((value) => !value)}>{open ? "상위 15개만" : "모두 보기"}</button>
      ) : null}
      {picked ? (
        <div>
          <p>{picked["가상 응답 예시 1"]}</p>
          <p>{picked["가상 응답 예시 2"]}</p>
          {roles.map((row) => (
            <p key={row.역할}>{row.역할} {(Number(row.언급률) * 100).toFixed(1)}%</p>
          ))}
        </div>
      ) : null}
    </div>
  )
}
