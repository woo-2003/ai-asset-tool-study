import schema from "../../../05_프로토타입/events.schema.json"
import { BLOCKS, field } from "./blocks"
import type { PortfolioData } from "./data"

export type IndexCounts = {
  findings: number
  segments: number
  kano: number
  correlations: number
  voices: number
  market: number
  feature: number
  prototype: number
  validation: number
  sources: number
}

function dashCount(id: string): number {
  return field(id, "항목")
    .split("\n")
    .filter((line) => line.trim().startsWith("- ")).length
}

export function bibliographyCount(): number {
  return ["papers_global", "papers_korea", "public_sources", "class_sources"].reduce((sum, id) => sum + dashCount(id), 0)
}

export function indexCounts(data: PortfolioData): IndexCounts {
  const steps = field("prototype", "단계")
    .split("\n")
    .filter((line) => /^\d+\./.test(line.trim())).length
  return {
    findings: data.results.h1.length,
    segments: data.results.hypotheses.filter((row) => /^H[2-6]$/.test(row.id)).length,
    kano: data.results.kano.length,
    correlations: data.results.corr_satisfaction.n_pairs,
    voices: (["T1", "T2", "T3"] as const).filter((key) => data.tf[key].length > 0).length,
    market: data.tracking.length + data.articles.length,
    feature: [...BLOCKS.keys()].filter((id) => id.startsWith("sub_")).length,
    prototype: steps,
    validation: schema.oneOf.length,
    sources: bibliographyCount(),
  }
}
