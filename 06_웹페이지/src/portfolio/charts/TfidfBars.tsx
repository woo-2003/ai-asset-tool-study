import type { Row } from "../data"

export function TfidfBars({ rows, mode, keyterms }: { rows: Row[]; mode: "P01" | "넥슨평균-나머지평균"; keyterms: Row[] }) {
  const part = rows.filter((row) => row.비교 === mode).slice(0, 10)
  const high = Math.max(...part.map((row) => Number(row.tfidf)), 0.01)
  const articleCount = new Map<string, number>()
  for (const row of keyterms) articleCount.set(row.단어, (articleCount.get(row.단어) ?? 0) + Number(row.언급기사수))
  return (
    <div className="chart">
      {part.map((row) => {
        const unseen = mode === "P01" && (articleCount.get(row.단어) ?? 0) === 0
        return (
          <div key={row.단어} className="tfidf-row">
            <div className="tfidf-name">
              <span>{row.단어}</span>
              {unseen ? <span className="status next">기사 0건</span> : null}
            </div>
            <div className="bar-track">
              <div className="bar-fill" style={{ width: `${(Number(row.tfidf) / high) * 100}%`, background: "var(--gray-700)" }} />
            </div>
            <div>{Number(row.tfidf).toFixed(2)}</div>
          </div>
        )
      })}
    </div>
  )
}
