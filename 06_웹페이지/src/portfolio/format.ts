export function minusSign(text: string): string {
  return text.replace(/(^|[^\d])-(?=\d)/g, "$1−")
}

export function formatMean(value: number): string {
  return minusSign(value.toFixed(2))
}

export function simTestLabel(code: string, names: Record<string, string>[]): string {
  const match = /^H(\d+)_([A-Z]\d+)(?:_S)?$/.exec(code)
  if (!match) return code
  const short = names.find((row) => row.항목 === match[2])?.짧은이름 ?? match[2]
  return `H${match[1]} ${short}(${match[2]})`
}

export function formatP(value: number): string {
  if (!Number.isFinite(value)) return ""
  if (value < 0.001) return "< .001"
  return value.toFixed(3).replace(/^0/, "")
}

export function formatPLabel(value: number): string {
  if (!Number.isFinite(value)) return ""
  if (value < 0.001) return "< .001"
  return `= ${value.toFixed(3).replace(/^0/, "")}`
}

const METRIC_PERCENT = new Set(["주지표", "되돌리기_비율", "실패율"])
const METRIC_DECIMAL = new Set(["내보내기까지_생성_평균", "사람당_생성_평균", "생성횟수_BA비"])
const METRIC_POINT = new Set(["차이", "CI95_하한", "CI95_상한"])

export function formatMetric(column: string, value: string): string {
  if (value == null || value === "") return ""
  const number = Number(value)
  if (!Number.isFinite(number)) return value
  if (METRIC_PERCENT.has(column)) return `${minusSign((number * 100).toFixed(1))}%`
  if (METRIC_DECIMAL.has(column)) return minusSign(number.toFixed(2))
  if (METRIC_POINT.has(column)) return `${number >= 0 ? "+" : ""}${minusSign((number * 100).toFixed(1))}%p`
  if (column === "평균_latency_ms") return `${Math.round(number)}ms`
  return value
}

export function asNumber(value: string): number {
  return Number(value)
}

export function axis(value: number, min: number, max: number, start: number, end: number): number {
  if (max === min) return (start + end) / 2
  return start + ((value - min) / (max - min)) * (end - start)
}

export function methodBody(markdown: string, name: string): string {
  const chunks = markdown.split(/\n(?=## )/)
  const found = chunks.find((chunk) => chunk.startsWith(`## ${name}\n`) || chunk.startsWith(`## ${name}\r`))
  if (!found) return "[내용 준비 중]"
  return found.replace(/^## [^\n]+\n/, "").trim()
}
