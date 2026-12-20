import { splitFields } from "./fields"

const rawFiles = import.meta.glob("../../content/*.md", { query: "?raw", import: "default", eager: true }) as Record<string, string>

export type Block = { id: string; lead: string; fields: Record<string, string>; body: string }

function parseFile(raw: string): { memo: string; blocks: Block[] } {
  const text = raw.replace(/\r\n/g, "\n")
  const start = text.search(/^## @/m)
  const memo = (start === -1 ? text : text.slice(0, start)).replace(/^# [^\n]+\n/, "").trim()
  if (start === -1) return { memo, blocks: [] }
  const blocks = text
    .slice(start)
    .split(/\n(?=## @)/)
    .map((part) => {
      const match = /^## @(\S+)\n([\s\S]*)$/.exec(part)
      if (!match) return null
      const split = splitFields(match[2])
      return { id: match[1], lead: split.lead, fields: split.fields, body: match[2].trim() }
    })
    .filter((block): block is Block => block !== null)
  return { memo, blocks }
}

const parsed = Object.entries(rawFiles)
  .filter(([path]) => !path.endsWith("/methods.md"))
  .map(([path, raw]) => ({ path, ...parseFile(raw) }))

export const BLOCKS = new Map<string, Block>()
export const BLOCK_FILE = new Map<string, string>()
for (const file of parsed) {
  const name = file.path.split("/").pop() ?? file.path
  for (const block of file.blocks) {
    BLOCKS.set(block.id, block)
    BLOCK_FILE.set(block.id, name)
  }
}

const findingsMemo = parsed.find((file) => file.path.includes("03_findings"))?.memo ?? ""
export const FINDINGS_CAPTION = findingsMemo.split("\n").map((line) => line.trim()).find((line) => line.length > 0) ?? ""

export function field(id: string, name: string): string {
  return BLOCKS.get(id)?.fields[name] ?? ""
}

export function lead(id: string): string {
  return BLOCKS.get(id)?.lead ?? ""
}

export function blockIds(): string[] {
  return [...BLOCKS.keys()]
}

export const SECTION_IDS = new Set([
  "top",
  "index",
  "role",
  "summary",
  "findings",
  "segments",
  "kano",
  "correlations",
  "voices",
  "market",
  "feature",
  "prototype",
  "validation",
  "method",
  "sources",
])

export const USED_BLOCKS = [
  "hero",
  "case_hero",
  "case_problem",
  "case_prototype",
  "case_validation",
  "case_role",
  "more",
  "page_role",
  "page_analysis",
  "page_design",
  "page_method",
  "reading_key",
  "not_found",
  "footer",
  "intro",
  "posting",
  "posting_fit",
  "business",
  "ai_news",
  "motivation",
  "card_01",
  "card_02",
  "card_03",
  "card_04",
  "card_note",
  "capabilities",
  "experience",
  "projects",
  "summary_head",
  "card_1",
  "card_2",
  "card_3",
  "summary_gap",
  "summary_conclusion",
  "summary_corr",
  "summary_outcomes",
  "summary_why",
  "findings",
  "gap",
  "ipa",
  "items",
  "priority_pick",
  "segments",
  "kano",
  "correlations",
  "corr",
  "outcomes",
  "h7",
  "h8",
  "voice",
  "market",
  "industry",
  "requirements",
  "tfidf",
  "nexon_vs_others",
  "network",
  "links",
  "article_period",
  "article_keyterms",
  "article_network",
  "copyright",
  "feature",
  "priority",
  "evidence",
  "criteria",
  "sub_01",
  "sub_02",
  "sub_03",
  "sub_04",
  "sub_05",
  "sub_06",
  "rules",
  "impact",
  "prototype",
  "validation",
  "events",
  "metrics",
  "ab",
  "power",
  "not_demand",
  "external",
  "method",
  "questions",
  "survey",
  "hypotheses",
  "planted",
  "cleaning",
  "data_sample",
  "data_denominator",
  "data_tests",
  "data_text",
  "data_reproduce",
  "data_display",
  "limits",
  "code_data",
  "revision",
  "ai_process",
  "sources",
  "papers_global",
  "papers_korea",
  "public_sources",
  "class_sources",
  "lists",
  "ai_log",
] as const

export function contentCards(): Record<string, string> {
  return Object.fromEntries([...BLOCKS.entries()].map(([id, block]) => [id, block.body]))
}
