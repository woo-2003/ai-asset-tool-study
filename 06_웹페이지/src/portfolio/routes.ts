import { BLOCK_FILE } from "./blocks"

const SECTION_PAGE: Record<string, string> = {
  role: "/role",
  summary: "/",
  findings: "/analysis",
  segments: "/analysis",
  kano: "/analysis",
  correlations: "/analysis",
  voices: "/analysis",
  market: "/analysis",
  feature: "/design",
  prototype: "/design",
  validation: "/design",
  method: "/method",
  sources: "/method",
}

const FILE_PAGE: Record<string, string> = {
  "01_role.md": "/role",
  "03_findings.md": "/analysis",
  "04_market.md": "/analysis",
  "05_feature.md": "/design",
  "06_validation.md": "/design",
  "07_method.md": "/method",
  "08_sources.md": "/method",
  "00_hero.md": "/",
  "00_case.md": "/",
  "02_summary.md": "/",
}

export function pageOfBlock(id: string): string | null {
  if (id === "summary_corr" || id === "summary_outcomes") return "/analysis"
  if (SECTION_PAGE[id]) return SECTION_PAGE[id]
  const file = BLOCK_FILE.get(id)
  if (!file) return null
  return FILE_PAGE[file] ?? null
}

export function legacyTarget(hash: string): string | null {
  const id = hash.replace(/^#/, "")
  if (!id) return null
  const page = pageOfBlock(id)
  if (!page) return null
  if (id === "role" || id === "summary") return page
  if (page === "/") return "/"
  return `${page}#${id}`
}
