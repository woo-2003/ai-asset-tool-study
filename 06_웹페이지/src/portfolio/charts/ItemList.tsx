import type { PortfolioData } from "../data"
import { candidateLegend, markColor } from "../config"
import { formatMean, formatPLabel } from "../format"
import { StatusBadge } from "../ui/Bits"

const KANO_OF: Record<string, string> = { E1: "K1", P1: "K2", G2: "K3", T4: "K4" }
const KANO_NAME: Record<string, string> = { K1: "부분 재생성", K2: "엔진용 내보내기", K3: "결과 비교", K4: "결과 위 팀 의견" }
const CAT: Record<string, string> = { A: "매력적", O: "일원적", M: "당연적", I: "무관심", R: "역방향", Q: "모순" }

export function ItemList({ data }: { data: PortfolioData }) {
  const gap = new Map(data.h1gap.map((row) => [row.항목, row]))
  const ipa = new Map(data.results.ipa.map((row) => [row.항목, row]))
  const kano = new Map(data.results.kano.map((row) => [row.기능, row]))
  const pri = new Map(data.priority.map((row) => [row.항목, row]))
  const short = new Map(data.names.map((row) => [row.항목, row.짧은이름]))
  const cand = new Set(data.results.candidate)
  const rows = [...data.results.h1].sort((a, b) => b.gap - a.gap)
  return (
    <div className="item-table">
      <div className="item-head">
        <span>항목</span>
        <span>중요도</span>
        <span>만족도</span>
        <span>차이</span>
        <span>보정 p</span>
        <span>우선 선택률</span>
        <span>후보</span>
        <span />
      </div>
      {rows.map((item) => {
        const source = gap.get(item.항목)
        const place = ipa.get(item.항목)
        const pick = pri.get(item.항목)
        const linked = KANO_OF[item.항목]
        const k = linked ? kano.get(linked) : undefined
        const name = short.get(item.항목) ?? ""
        const importance = formatMean(place?.중요도 ?? Number.NaN)
        const satisfaction = formatMean(place?.만족도 ?? Number.NaN)
        const gapText = formatMean(item.gap)
        const pText = formatPLabel(item.p_holm)
        const rate = pick ? `${(Number(pick["우선 선택률"]) * 100).toFixed(1)}%` : ""
        const kanoText = k
          ? `${linked} ${KANO_NAME[linked]}, ${CAT[k.최빈] ?? k.최빈}, CS+ ${formatMean(k["CS+"])}, CS− ${formatMean(k["CS-"])}`
          : "—"
        return (
          <details key={item.항목}>
            <summary>
              <span className="item-name">
                <strong>{item.항목}</strong> {name}
                {cand.has(item.항목) ? <StatusBadge value="후보" /> : null}
              </span>
              <span className="num item-num">{importance}</span>
              <span className="num item-num">{satisfaction}</span>
              <span className="num item-num">{gapText}</span>
              <span className="num item-num">{pText}</span>
              <span className="num item-num">{rate}</span>
              <span className="item-badge">{cand.has(item.항목) ? <StatusBadge value="후보" /> : null}</span>
              <span className="item-mobile">
                중요도 {importance}, 만족도 {satisfaction}, 차이 {gapText}, 보정 p {pText}, 선택 {rate}
              </span>
              <span className="item-mark" aria-hidden="true" />
            </summary>
            <dl className="item-detail">
              <dt>문항</dt>
              <dd>{source?.문항}</dd>
              <dt>유효 인원</dt>
              <dd>{source?.n}</dd>
              <dt>95% 신뢰구간</dt>
              <dd>
                {formatMean(item.ci[0])}~{formatMean(item.ci[1])}
              </dd>
              <dt>효과 크기 dz</dt>
              <dd>{formatMean(item.dz)}</dd>
              <dt>IPA 칸</dt>
              <dd>
                평균 기준 {place?.사분면_평균기준} / 3점 기준 {place?.사분면_3점기준}
              </dd>
              <dt>연결된 Kano</dt>
              <dd>{kanoText}</dd>
              <dt>대표 가상 응답</dt>
              <dd>{pick?.["대표 가상 응답"] || "—"}</dd>
            </dl>
          </details>
        )
      })}
    </div>
  )
}

export function PriorityBars({ data }: { data: PortfolioData }) {
  const short = new Map(data.names.map((row) => [row.항목, row.짧은이름]))
  const rows = [...data.priority].sort((a, b) => Number(b["우선 선택률"]) - Number(a["우선 선택률"]))
  const high = Math.max(...rows.map((row) => Number(row["우선 선택률"])), 0.01)
  return (
    <div className="chart">
      {rows.map((row) => {
        const rate = Number(row["우선 선택률"])
        const name = short.get(row.항목) ?? ""
        const label = `${row.항목} ${name}, 우선 선택률 ${(rate * 100).toFixed(1)}%`
        return (
          <div key={row.항목} className="bar-row" tabIndex={0} role="group" aria-label={label}>
            <div><strong>{row.항목}</strong> {name}</div>
            <div className="bar-track">
              <div className="bar-fill" style={{ width: `${(rate / high) * 100}%`, background: markColor(row.항목, data.results.candidate, "bar") }} />
            </div>
            <div>{(rate * 100).toFixed(1)}%</div>
          </div>
        )
      })}
      <p className="legend">{candidateLegend(data.results.candidate)}</p>
    </div>
  )
}
