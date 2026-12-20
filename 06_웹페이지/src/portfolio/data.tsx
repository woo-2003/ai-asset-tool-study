import { createContext, useContext, useEffect, useState } from "react"
import type { ReactNode } from "react"
import { Loading } from "./ui/Loading"

export type Row = Record<string, string>

export type H1Item = {
  항목: string
  label: string
  gap: number
  ci: [number, number]
  p_holm: number
  dz: number
}

export type IpaItem = {
  항목: string
  중요도: number
  만족도: number
  사분면_평균기준: string
  사분면_3점기준: string
  바뀜: string
}

export type Hypothesis = {
  id: string
  test: string
  statistic?: number
  p_holm: number
  effect: number
  effect_name: string
  direction?: string
  supported: boolean
}

export type Results = {
  data_note: string
  generated_at: string
  n_raw: number
  n_clean: number
  h1: H1Item[]
  ipa: IpaItem[]
  hypotheses: Hypothesis[]
  candidate: string[]
  kano: { 기능: string; 최빈: string; "CS+": number; "CS-": number }[]
  priority_table: (Record<string, string | number | null> & { 항목: string })[]
  sim: {
    n_for_80pct: { n: number; k: number; m: number }
    false_positive: { rate: number; sentence: string }
    h4: { sentence: string; seconds: number; n: number | null } | null
  }
  ab: { per_group: number; per_group_clustered: number[] }
  text: { top_T1: string[]; posting_tfidf_P01: string[] }
  articles: {
    periods: { period: string; n_docs: number; n_tokens: number; top: { word: string; per_1000: number; n_docs: number; count: number }[] }[]
    cooccurrence: { unit: string; min_sentences: number; edges: number; top_n: number }
  }
  corr_satisfaction: {
    n_pairs: number
    n_holm_sig: number
    top_abs_rho: { a: string; b: string; name_a: string; name_b: string; n: number; rho: number; p_holm: number }[]
  }
  corr_outcomes: {
    pairs: { a: string; b: string; name_a: string; name_b: string; n: number; rho: number; p: number; p_holm: number; sig: boolean }[]
  }
}

export type PortfolioData = {
  results: Results
  names: Row[]
  exclusion: Row[]
  groups: Row[]
  kano: Row[]
  h7: Row[]
  h8: Row[]
  priority: Row[]
  tf: Record<"T1" | "T2" | "T3", Row[]>
  tfRole: Row[]
  tfidf: Row[]
  simRows: Row[]
  metrics: Row[]
  articles: Row[]
  tracking: Row[]
  respondents: Row[]
  h1gap: Row[]
  corrSat: Row[]
  corrOut: Row[]
  articlePeriod: Row[]
  articleKeyterms: Row[]
  postingLinks: Row[]
}

const files = {
  results: "/data/results.json",
  names: "/data/tables/item_short_names.json",
  exclusion: "/data/tables/01_exclusion.json",
  groups: "/data/tables/05_h2_h6.json",
  kano: "/data/tables/06_kano.json",
  h7: "/data/tables/07_h7.json",
  h8: "/data/tables/08_h8_test.json",
  priority: "/data/tables/10_priority_table.json",
  t1: "/data/tables/10_tf_T1.json",
  t2: "/data/tables/10_tf_T2.json",
  t3: "/data/tables/10_tf_T3.json",
  tfRole: "/data/tables/10_tf_role.json",
  tfidf: "/data/tables/11_posting_tfidf.json",
  simRows: "/data/tables/12_sim_summary.json",
  metrics: "/data/tables/metrics.json",
  articles: "/data/tables/articles.json",
  tracking: "/data/tables/tracking.json",
  respondents: "/data/tables/01_respondents.json",
  h1gap: "/data/tables/03_h1_gap.json",
  corrSat: "/data/tables/09_corr_satisfaction.json",
  corrOut: "/data/tables/09b_corr_outcomes.json",
  articlePeriod: "/data/tables/11_article_period.json",
  articleKeyterms: "/data/tables/11_article_keyterms.json",
  postingLinks: "/data/tables/posting_links.json",
} as const

async function loadJson<T>(path: string): Promise<T> {
  const response = await fetch(path)
  if (!response.ok) throw new Error(path)
  return response.json() as Promise<T>
}

let pending: Promise<PortfolioData> | null = null

export function clearPortfolioCache() {
  pending = null
}

export function loadPortfolioData(): Promise<PortfolioData> {
  if (!pending) {
    pending = Promise.all([
      loadJson<Results>(files.results),
      loadJson<Row[]>(files.names),
      loadJson<Row[]>(files.exclusion),
      loadJson<Row[]>(files.groups),
      loadJson<Row[]>(files.kano),
      loadJson<Row[]>(files.h7),
      loadJson<Row[]>(files.h8),
      loadJson<Row[]>(files.priority),
      loadJson<Row[]>(files.t1),
      loadJson<Row[]>(files.t2),
      loadJson<Row[]>(files.t3),
      loadJson<Row[]>(files.tfRole),
      loadJson<Row[]>(files.tfidf),
      loadJson<Row[]>(files.simRows),
      loadJson<Row[]>(files.metrics),
      loadJson<Row[]>(files.articles),
      loadJson<Row[]>(files.tracking),
      loadJson<Row[]>(files.respondents),
      loadJson<Row[]>(files.h1gap),
      loadJson<Row[]>(files.corrSat),
      loadJson<Row[]>(files.corrOut),
      loadJson<Row[]>(files.articlePeriod),
      loadJson<Row[]>(files.articleKeyterms),
      loadJson<Row[]>(files.postingLinks),
    ])
      .then((loaded) => {
        const [results, names, exclusion, groups, kano, h7, h8, priority, t1, t2, t3, tfRole, tfidf, simRows, metrics, articles, tracking, respondents, h1gap, corrSat, corrOut, articlePeriod, articleKeyterms, postingLinks] = loaded
        return {
          results,
          names,
          exclusion,
          groups,
          kano,
          h7,
          h8,
          priority,
          tf: { T1: t1, T2: t2, T3: t3 },
          tfRole,
          tfidf,
          simRows,
          metrics,
          articles,
          tracking,
          respondents,
          h1gap,
          corrSat,
          corrOut,
          articlePeriod,
          articleKeyterms,
          postingLinks,
        }
      })
      .catch((error: unknown) => {
        pending = null
        throw error
      })
  }
  return pending
}

const DataContext = createContext<PortfolioData | null>(null)

export function useData(): PortfolioData {
  const value = useContext(DataContext)
  if (!value) throw new Error("데이터가 없습니다.")
  return value
}

export function DataProvider({ children, initial = null }: { children: ReactNode; initial?: PortfolioData | null }) {
  const [data, setData] = useState<PortfolioData | null>(initial)
  const [error, setError] = useState("")
  const [attempt, setAttempt] = useState(0)

  useEffect(() => {
    if (initial) return
    let alive = true
    setError("")
    loadPortfolioData()
      .then((loaded) => {
        if (alive) setData(loaded)
      })
      .catch(() => {
        if (alive) setError("데이터를 읽지 못했습니다. 인터넷 연결을 확인한 뒤 다시 시도해 주세요.")
      })
    return () => {
      alive = false
    }
  }, [initial, attempt])

  if (error) {
    return (
      <div className="load-error" role="alert">
        <p>{error}</p>
        <button
          type="button"
          onClick={() => {
            clearPortfolioCache()
            setData(null)
            setAttempt((value) => value + 1)
          }}
        >
          다시 시도
        </button>
      </div>
    )
  }
  if (!data) return <Loading />
  return <DataContext.Provider value={data}>{children}</DataContext.Provider>
}
