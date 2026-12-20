import type { Results, Row } from "../data"
import { DataTable } from "../ui/Bits"

export function ArticlePeriod({ results }: { results: Results }) {
  const periods = results.articles.periods
  const high = Math.max(...periods.flatMap((period) => period.top.slice(0, 8).map((item) => item.per_1000)), 1)
  return (
    <div className="chart">
      <div className="period-grid">
        {periods.map((period) => (
          <div key={period.period}>
            <h3 className="mini-title">{period.period}, {period.n_docs}건, {period.n_tokens.toLocaleString("ko-KR")}단어</h3>
            {period.top.slice(0, 8).map((item) => (
              <div key={item.word} className="bar-row" style={{ gridTemplateColumns: "96px minmax(0,1fr) 48px" }}>
                <div>{item.word}</div>
                <div className="bar-track">
                  <div className="bar-fill" style={{ width: `${(item.per_1000 / high) * 100}%`, background: "var(--gray-700)" }} />
                </div>
                <div>{item.per_1000.toFixed(1)}</div>
              </div>
            ))}
          </div>
        ))}
      </div>
      <details>
        <summary>표로 보기</summary>
        <DataTable
          label="시기별 단어"
          rows={periods.flatMap((period) => period.top.slice(0, 8).map((item) => ({ 시기: period.period, 단어: item.word, 천단어당: item.per_1000.toFixed(1) })))}
          columns={[
            { key: "시기", label: "시기" },
            { key: "단어", label: "단어" },
            { key: "천단어당", label: "천 단어당", align: "right" },
          ]}
        />
      </details>
    </div>
  )
}

export function ArticleKeyterms({ tfidf, keyterms }: { tfidf: Row[]; keyterms: Row[] }) {
  const words = tfidf.filter((row) => row.비교 === "P01").slice(0, 10).map((row) => row.단어)
  const periods = [...new Set(keyterms.map((row) => row.시기))]
  const cell = (word: string, period: string) => keyterms.find((row) => row.단어 === word && row.시기 === period)
  const sumDocs = (word: string) => keyterms.filter((row) => row.단어 === word).reduce((sum, row) => sum + Number(row.언급기사수), 0)
  return (
    <div className="table-wrap" tabIndex={0} role="group" aria-label="공고 단어의 기사 등장">
      <table className="data-table" style={{ minWidth: 560 }}>
        <thead>
          <tr>
            <th>단어</th>
            {periods.map((period) => <th key={period}>{period}</th>)}
            <th>언급 기사 합</th>
          </tr>
        </thead>
        <tbody>
          {words.map((word) => {
            const total = sumDocs(word)
            return (
              <tr key={word}>
                <td>{total === 0 ? <strong>{word} 기사 0건</strong> : word}</td>
                {periods.map((period) => {
                  const value = Number(cell(word, period)?.천단어당 ?? 0)
                  return <td key={period}>{value === 0 ? "—" : <><span style={{ display: "inline-block", width: Math.max(4, value), height: Math.max(4, Math.min(12, value)), borderRadius: "50%", background: "var(--gray-700)", marginRight: 6 }} />{value.toFixed(2)}</>}</td>
                })}
                <td className="num">{total}</td>
              </tr>
            )
          })}
        </tbody>
      </table>
    </div>
  )
}

export function RespondentBars({ rows }: { rows: Row[] }) {
  const variables = [...new Set(rows.map((row) => row.변수))]
  return (
    <div className="respondent-grid">
      {variables.map((variable) => {
        const part = rows.filter((row) => row.변수 === variable)
        return (
          <div key={variable} tabIndex={0}>
            <h3 className="mini-title">{variable}</h3>
            {part.map((row) => {
              const ratio = Number(row.비율)
              return (
                <div key={row.집단} className="respondent-row">
                  <div>{row.집단}</div>
                  <div className="bar-track">
                    <div className="bar-fill" style={{ width: `${ratio * 100}%`, background: "var(--gray-700)" }} />
                  </div>
                  <div className="respondent-value">
                    {row.인원}명 ({(ratio * 100).toFixed(1)}%)
                  </div>
                </div>
              )
            })}
          </div>
        )
      })}
    </div>
  )
}

export function ExclusionFlow({ rows }: { rows: Row[] }) {
  const steps = rows.map((row, index) => {
    if (index === 0) return `원본 ${row["처리 후 행 수"]}`
    return `${row.단계} −${row["뺀 수"]}`
  })
  const last = rows[rows.length - 1]
  if (last) steps.push(`분석 ${last["처리 후 행 수"]}`)
  return (
    <div className="flow" role="group" aria-label="응답 제외 단계">
      {steps.map((step) => (
        <div key={step} className="flow-step">{step}</div>
      ))}
    </div>
  )
}
