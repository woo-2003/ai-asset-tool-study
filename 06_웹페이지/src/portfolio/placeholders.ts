import { minusSign } from "./format"
import type { Calc } from "./calc"
import type { Results, Row } from "./data"

export type PlaceholderData = {
  results: Results
  metrics: Row[]
  calc: Calc
}

const TOKEN = /\{\{([^}]+)\}\}/g

function dig(value: unknown, parts: string[]): unknown {
  let current = value
  for (const part of parts) {
    if (current == null || typeof current !== "object") return undefined
    if (Array.isArray(current)) {
      const index = Number(part)
      current = Number.isInteger(index) ? current[index] : undefined
    } else {
      current = (current as Record<string, unknown>)[part]
    }
  }
  return current
}

function findRow(rows: readonly object[], key: string, id: string): Record<string, unknown> | undefined {
  return rows.find((row) => (row as Record<string, unknown>)[key] === id) as Record<string, unknown> | undefined
}

export function lookupPlaceholder(path: string, data: PlaceholderData): unknown {
  if (path === "cand") return data.results.candidate.join(", ")
  const parts = path.split(".")
  const [head, id, ...rest] = parts
  if (head === "n_raw" || head === "n_clean" || head === "generated_at") return data.results[head]
  if (head === "h1") return dig(findRow(data.results.h1, "항목", id), rest)
  if (head === "ipa") return dig(findRow(data.results.ipa, "항목", id), rest)
  if (head === "pri") return dig(findRow(data.results.priority_table, "항목", id), rest)
  if (head === "hyp") return dig(findRow(data.results.hypotheses, "id", id), rest)
  if (head === "kano") return dig(findRow(data.results.kano, "기능", id), rest)
  if (head === "metrics") return dig(findRow(data.metrics, "그룹", id), rest)
  if (head === "sim" || head === "ab" || head === "text" || head === "articles" || head === "corr_satisfaction" || head === "corr_outcomes") {
    return dig(data.results[head], parts.slice(1))
  }
  if (head === "calc") return dig(data.calc, parts.slice(1))
  return undefined
}

export function formatPlaceholder(value: unknown, format: string | undefined): string | null {
  if (value == null || value === "") return null
  if (!format) return String(value)
  const number = typeof value === "number" ? value : Number(value)
  if (!Number.isFinite(number)) return null
  if (format === "2") return minusSign(number.toFixed(2))
  if (format === "1") return minusSign(number.toFixed(1))
  if (format === "int") return minusSign(String(Math.round(number)))
  if (format === "pct") return `${minusSign((number * 100).toFixed(1))}%`
  if (format === "p") {
    if (number < 0.001) return "< .001"
    return `= ${number.toFixed(3).replace(/^0/, "")}`
  }
  return null
}

export function fillPlaceholders(text: string, data: PlaceholderData): { text: string; missing: string[] } {
  const missing: string[] = []
  const filled = text.replace(TOKEN, (_whole, token: string) => {
    const bar = token.indexOf("|")
    const path = bar === -1 ? token : token.slice(0, bar)
    const format = bar === -1 ? undefined : token.slice(bar + 1)
    const rendered = formatPlaceholder(lookupPlaceholder(path, data), format)
    if (rendered == null) {
      missing.push(path)
      return `[숫자 없음: ${path}]`
    }
    return rendered
  })
  return { text: filled, missing }
}
