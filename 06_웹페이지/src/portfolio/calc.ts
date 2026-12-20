import type { PortfolioData } from "./data"

export type Calc = {
  valid_pairs: number
  total_cells: number
  missing_s: number
  top_satisfaction: { item: string; value: number }
  tf_valid: { T1: number; T2: number; T3: number }
}

export function buildCalc(data: Pick<PortfolioData, "results" | "h1gap" | "tf">): Calc {
  const validPairs = data.h1gap.reduce((sum, row) => sum + Number(row.n), 0)
  const totalCells = 16 * data.results.n_clean
  const ranked = [...data.h1gap].sort((a, b) => Number(b.S평균) - Number(a.S평균))
  const top = ranked[0]
  return {
    valid_pairs: validPairs,
    total_cells: totalCells,
    missing_s: totalCells - validPairs,
    top_satisfaction: { item: top?.항목 ?? "", value: Number(top?.S평균 ?? NaN) },
    tf_valid: {
      T1: Number(data.tf.T1[0]?.valid ?? NaN),
      T2: Number(data.tf.T2[0]?.valid ?? NaN),
      T3: Number(data.tf.T3[0]?.valid ?? NaN),
    },
  }
}
