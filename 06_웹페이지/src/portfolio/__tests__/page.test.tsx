import { renderToStaticMarkup } from "react-dom/server"
import { MemoryRouter } from "react-router-dom"
import { describe, expect, it } from "vitest"
import { data } from "./placeholders.test"
import { SiteRoutes } from "../../App"
import { legacyTarget, pageOfBlock } from "../routes"
import { PROTOTYPED } from "../config"
import methods from "../../../content/methods.md?raw"
import network from "../../../public/data/figures/11_network.png"
import results from "../../../public/data/results.json"
import names from "../../../public/data/tables/item_short_names.json"
import metrics from "../../../public/data/tables/metrics.json"
import screen from "../../../public/data/screens/1280x720.png"
import { GapBars } from "../charts/GapBars"
import { IpaScatter } from "../charts/IpaScatter"
import type { H1Item, IpaItem, Row } from "../data"
import { methodBody } from "../format"
import { metricTableRows } from "../sections/Validation"

describe("sync-data", () => {
  it("결과 파일과 그림이 있다", () => {
    expect(results.n_clean).toBeGreaterThan(0)
    expect(results.generated_at.length).toBeGreaterThan(0)
    expect(JSON.stringify(results)).not.toContain("NaN")
    expect(network.length).toBeGreaterThan(0)
    expect(screen.length).toBeGreaterThan(0)
    expect(metrics.length).toBeGreaterThan(0)
  })
})

describe("차트", () => {
  it("IPA와 차이 막대의 aria-label에 숫자가 있다", () => {
    const ipa = renderToStaticMarkup(<IpaScatter ipa={results.ipa as IpaItem[]} names={names as Row[]} />)
    const gap = renderToStaticMarkup(<GapBars items={results.h1 as H1Item[]} />)
    expect(ipa).toContain('aria-label="E1 부분 재생성, 중요도 4.32, 만족도 2.52, 차이 1.80"')
    expect(gap).toContain("1.80")
    expect(gap).toContain("유의")
  })
})

const PAGES = [
  { path: "/", ids: ["top", "problem", "finding", "solution", "case-prototype", "case-validation", "case-role", "more"] },
  { path: "/role", ids: ["role"] },
  { path: "/analysis", ids: ["findings", "segments", "kano", "correlations", "voices", "market"] },
  { path: "/design", ids: ["feature", "prototype", "validation"] },
  { path: "/method", ids: ["method", "sources"] },
  { path: "/없는-주소", ids: [] as string[] },
]

function renderPage(path: string) {
  return renderToStaticMarkup(
    <MemoryRouter initialEntries={[path]}>
      <SiteRoutes initial={data} />
    </MemoryRouter>,
  )
}

describe("정적 페이지", () => {
  it.each(PAGES)("$path 에 h1이 하나이고 자리표시자가 없다", ({ path, ids }) => {
    const html = renderPage(path)
    expect(html).not.toContain("[숫자 없음")
    expect(html).not.toContain("{{")
    expect(html.match(/<h1[\s>]/g) ?? []).toHaveLength(1)
    expect(html.match(/<main[\s>]/g) ?? []).toHaveLength(1)
    const found = [...html.matchAll(/id="([^"]+)"/g)].map((match) => match[1])
    for (const id of ids) expect(found.filter((item) => item === id)).toHaveLength(1)
  })

  it("블록이 있는 페이지를 찾는다", () => {
    expect(pageOfBlock("survey")).toBe("/method")
    expect(pageOfBlock("kano")).toBe("/analysis")
    expect(pageOfBlock("summary_corr")).toBe("/analysis")
  })

  it("옛 해시를 새 주소로 바꾼다", () => {
    expect(legacyTarget("#kano")).toBe("/analysis#kano")
    expect(legacyTarget("#role")).toBe("/role")
    expect(legacyTarget("#없는id")).toBeNull()
  })
})

describe("시제품 항목", () => {
  it("PROTOTYPED가 후보 목록에 있다", () => {
    expect(results.candidate).toContain(PROTOTYPED)
  })
})

describe("지표 표", () => {
  it("주지표 행의 차이와 신뢰구간을 적는다", () => {
    const primary = metricTableRows(metrics as Row[]).find((row) => row.지표.startsWith("핵심 지표"))
    expect(primary?.차이).toBe("+8.0%p")
    expect(primary?.구간).toBe("+1.0%p ~ +15.5%p")
  })
})

describe("방법 틀", () => {
  it("IPA 절을 찾는다", () => {
    expect(methodBody(methods, "IPA")).toContain("집중 개선")
  })
})
