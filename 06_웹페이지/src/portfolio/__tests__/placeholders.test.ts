import { describe, expect, it } from "vitest"
import resultsJson from "../../../public/data/results.json"
import names from "../../../public/data/tables/item_short_names.json"
import exclusion from "../../../public/data/tables/01_exclusion.json"
import respondents from "../../../public/data/tables/01_respondents.json"
import h1gap from "../../../public/data/tables/03_h1_gap.json"
import groups from "../../../public/data/tables/05_h2_h6.json"
import kano from "../../../public/data/tables/06_kano.json"
import h7 from "../../../public/data/tables/07_h7.json"
import h8 from "../../../public/data/tables/08_h8_test.json"
import corrSat from "../../../public/data/tables/09_corr_satisfaction.json"
import corrOut from "../../../public/data/tables/09b_corr_outcomes.json"
import priority from "../../../public/data/tables/10_priority_table.json"
import t1 from "../../../public/data/tables/10_tf_T1.json"
import t2 from "../../../public/data/tables/10_tf_T2.json"
import t3 from "../../../public/data/tables/10_tf_T3.json"
import tfRole from "../../../public/data/tables/10_tf_role.json"
import tfidf from "../../../public/data/tables/11_posting_tfidf.json"
import articlePeriod from "../../../public/data/tables/11_article_period.json"
import articleKeyterms from "../../../public/data/tables/11_article_keyterms.json"
import simRows from "../../../public/data/tables/12_sim_summary.json"
import metrics from "../../../public/data/tables/metrics.json"
import articles from "../../../public/data/tables/articles.json"
import tracking from "../../../public/data/tables/tracking.json"
import postingLinks from "../../../public/data/tables/posting_links.json"
import { blockIds, contentCards, USED_BLOCKS } from "../blocks"
import { buildCalc } from "../calc"
import { cardMismatches } from "../cards"
import { indexCounts } from "../counts"
import type { PortfolioData, Results, Row } from "../data"
import { splitFields } from "../fields"
import { formatMean, formatMetric } from "../format"
import { fillPlaceholders, formatPlaceholder } from "../placeholders"
import { eventRows } from "../sections/Validation"

const files = import.meta.glob("../../../content/*.md", { query: "?raw", import: "default", eager: true }) as Record<string, string>

const data: PortfolioData = {
  results: resultsJson as unknown as Results,
  names: names as Row[],
  exclusion: exclusion as Row[],
  groups: groups as Row[],
  kano: kano as Row[],
  h7: h7 as Row[],
  h8: h8 as Row[],
  priority: priority as Row[],
  tf: { T1: t1 as Row[], T2: t2 as Row[], T3: t3 as Row[] },
  tfRole: tfRole as Row[],
  tfidf: tfidf as Row[],
  simRows: simRows as Row[],
  metrics: metrics as Row[],
  articles: articles as Row[],
  tracking: tracking as Row[],
  respondents: respondents as Row[],
  h1gap: h1gap as Row[],
  corrSat: corrSat as Row[],
  corrOut: corrOut as Row[],
  articlePeriod: articlePeriod as Row[],
  articleKeyterms: articleKeyterms as Row[],
  postingLinks: postingLinks as Row[],
}

describe("본문", () => {
  it("자리표시자를 모두 채운다", () => {
    const calc = buildCalc(data)
    const missing = Object.values(files).flatMap((text) => fillPlaceholders(text, { results: data.results, metrics: data.metrics, calc }).missing)
    expect(missing).toEqual([])
  })

  it("칸을 나누고 첫 칸 앞을 lead로 둔다", () => {
    const split = splitFields("앞글\n\n### 제목\n한 줄\n두 줄\n### 본문\n본문")
    expect(split.lead).toBe("앞글")
    expect(split.fields.제목).toBe("한 줄\n두 줄")
    expect(split.fields.본문).toBe("본문")
  })

  it("본문 블록과 화면 블록이 같다", () => {
    const mismatch = cardMismatches(contentCards(), USED_BLOCKS)
    expect(mismatch.onlyContent).toEqual([])
    expect(mismatch.onlyCards).toEqual([])
    expect(blockIds().length).toBe(USED_BLOCKS.length)
  })
})

describe("계산", () => {
  it("예상한 합계와 만족도 1위를 낸다", () => {
    const calc = buildCalc(data)
    expect(calc.valid_pairs).toBe(4580)
    expect(calc.total_cells).toBe(4800)
    expect(calc.missing_s).toBe(220)
    expect(calc.top_satisfaction.item).toBe("E3")
    expect(calc.top_satisfaction.value.toFixed(2)).toBe("3.65")
    expect(calc.tf_valid).toEqual({ T1: 214, T2: 218, T3: 211 })
  })

  it("목차 숫자가 예상과 같다", () => {
    expect(indexCounts(data)).toEqual({
      findings: 16,
      segments: 5,
      kano: 4,
      correlations: 120,
      voices: 3,
      market: 28,
      feature: 6,
      prototype: 4,
      validation: 7,
      sources: 27,
    })
  })
})

describe("고친 표", () => {
  it("undo와 redo를 한 칸에 쓴다", () => {
    expect(eventRows().some((row) => row.이벤트 === "undo / redo")).toBe(true)
  })

  it("지표를 보여 주기 전에 서식을 붙인다", () => {
    expect(formatMetric("주지표", "0.35")).toBe("35.0%")
    expect(formatMetric("내보내기까지_생성_평균", "6")).toBe("6.00")
    expect(formatMetric("차이", "0.08")).toBe("+8.0%p")
    expect(formatMetric("평균_latency_ms", "901.8")).toBe("902ms")
    expect(formatMetric("주지표", "")).toBe("")
  })

  it("음수는 마이너스 기호로 쓴다", () => {
    expect(formatMean(-0.61)).toBe("−0.61")
    expect(formatPlaceholder(-0.61, "2")).toBe("−0.61")
  })
})

export { data }
