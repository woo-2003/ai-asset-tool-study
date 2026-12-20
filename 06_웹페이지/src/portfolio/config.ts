// 05_feature.md @priority 결과와 @prototype에서 시제품으로 만든 항목
export const PROTOTYPED = "E1"

export function markColor(item: string, candidates: readonly string[], kind: "bar" | "dot"): string {
  if (item === PROTOTYPED) return "var(--blue)"
  if (candidates.includes(item)) return "var(--gray-700)"
  return kind === "dot" ? "var(--gray-400)" : "var(--gray-300)"
}

export function candidateLegend(candidates: readonly string[], includeOther = true): string {
  const rest = candidates.filter((item) => item !== PROTOTYPED).join(", ")
  const base = `파란 막대는 시제품으로 만든 부분 재생성(${PROTOTYPED})입니다. 진회색은 다른 후보 ${rest || "없음"}입니다.`
  return includeOther ? `${base} 연회색은 그 밖입니다.` : base
}
