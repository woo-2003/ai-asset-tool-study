import { copyFile, mkdir, readFile, writeFile } from "node:fs/promises"
import { dirname, resolve } from "node:path"
import { fileURLToPath } from "node:url"

const webRoot = resolve(dirname(fileURLToPath(import.meta.url)), "..")
const repoRoot = resolve(webRoot, "..")
const dataRoot = resolve(webRoot, "public/data")

const tables = [
  "01_exclusion.csv",
  "01_respondents.csv",
  "03_h1_gap.csv",
  "05_h2_h6.csv",
  "06_kano.csv",
  "07_h7.csv",
  "08_h8_test.csv",
  "09_corr_satisfaction.csv",
  "09b_corr_outcomes.csv",
  "10_priority_table.csv",
  "10_tf_T1.csv",
  "10_tf_T2.csv",
  "10_tf_T3.csv",
  "10_tf_role.csv",
  "11_posting_tfidf.csv",
  "11_article_period.csv",
  "11_article_keyterms.csv",
  "12_sim_summary.csv",
  "12_ab_sample_size.csv",
]

const figures = [
  "07_E1S_adopt_band.png",
  "08_coef.png",
  "10_wordcloud_T1.png",
  "10_wordcloud_T2.png",
  "10_wordcloud_T3.png",
  "11_network.png",
  "11_article_network.png",
]

const screens = ["1280x720.png", "1024x768.png", "hero_workspace.png"]

export function parseTable(text, delimiter) {
  const rows = []
  let row = []
  let cell = ""
  let quoted = false
  const source = text.replace(/^\uFEFF/, "").replace(/\r\n/g, "\n").replace(/\r/g, "\n")
  for (let index = 0; index < source.length; index += 1) {
    const char = source[index]
    if (quoted) {
      if (char === '"') {
        if (source[index + 1] === '"') {
          cell += '"'
          index += 1
        } else quoted = false
      } else cell += char
      continue
    }
    if (char === '"') quoted = true
    else if (char === delimiter) {
      row.push(cell)
      cell = ""
    } else if (char === "\n") {
      row.push(cell)
      if (row.some((value) => value !== "")) rows.push(row)
      row = []
      cell = ""
    } else cell += char
  }
  if (cell !== "" || row.length) {
    row.push(cell)
    if (row.some((value) => value !== "")) rows.push(row)
  }
  const [header, ...body] = rows
  return body.map((values) => Object.fromEntries(header.map((key, index) => [key, values[index] ?? ""])))
}

export async function syncData() {
  await mkdir(resolve(dataRoot, "tables"), { recursive: true })
  await mkdir(resolve(dataRoot, "figures"), { recursive: true })
  await mkdir(resolve(dataRoot, "screens"), { recursive: true })

  const resultsPath = resolve(repoRoot, "04_분석/out/results.json")
  const resultsText = (await readFile(resultsPath, "utf8")).replace(/\bNaN\b/g, "null")
  JSON.parse(resultsText)
  await writeFile(resolve(dataRoot, "results.json"), resultsText)

  const tableDir = resolve(repoRoot, "04_분석/out/tables")
  for (const name of tables) {
    const text = await readFile(resolve(tableDir, name), "utf8")
    const json = parseTable(text, ",")
    await writeFile(resolve(dataRoot, "tables", name.replace(/\.csv$/, ".json")), JSON.stringify(json))
  }

  const names = await readFile(resolve(repoRoot, "04_분석/item_short_names.csv"), "utf8")
  await writeFile(resolve(dataRoot, "tables/item_short_names.json"), JSON.stringify(parseTable(names, ",")))

  const metrics = await readFile(resolve(repoRoot, "05_프로토타입/out/metrics.csv"), "utf8")
  await writeFile(resolve(dataRoot, "tables/metrics.json"), JSON.stringify(parseTable(metrics, ",")))

  const articles = await readFile(resolve(repoRoot, "03_데이터/corpus/articles.csv"), "utf8")
  await writeFile(resolve(dataRoot, "tables/articles.json"), JSON.stringify(parseTable(articles, ",")))

  const tracking = await readFile(resolve(repoRoot, "03_데이터/corpus/tracking.tsv"), "utf8")
  await writeFile(resolve(dataRoot, "tables/tracking.json"), JSON.stringify(parseTable(tracking, "\t")))

  const postingLinks = await readFile(resolve(repoRoot, "03_데이터/corpus/posting_links.csv"), "utf8")
  await writeFile(resolve(dataRoot, "tables/posting_links.json"), JSON.stringify(parseTable(postingLinks, ",")))

  for (const name of figures) {
    await copyFile(resolve(repoRoot, "04_분석/out/figures", name), resolve(dataRoot, "figures", name))
  }
  for (const name of screens) {
    await copyFile(resolve(repoRoot, "05_프로토타입/out/screens", name), resolve(dataRoot, "screens", name))
  }
}

if (process.argv[1] && fileURLToPath(import.meta.url) === resolve(process.argv[1])) {
  await syncData()
}
