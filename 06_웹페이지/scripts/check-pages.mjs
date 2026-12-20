import { spawn } from "node:child_process"
import { mkdir, readdir, readFile, rm, writeFile } from "node:fs/promises"
import { dirname, resolve } from "node:path"
import { fileURLToPath } from "node:url"
import AxeBuilder from "@axe-core/playwright"
import { chromium } from "playwright"

const webRoot = resolve(dirname(fileURLToPath(import.meta.url)), "..")
const base = process.env.BASE_URL ?? "http://127.0.0.1:4173"
const ownPreview = !process.env.BASE_URL
const local = ownPreview

const PAGES = [
  { path: "/", key: "home" },
  { path: "/role", key: "role" },
  { path: "/analysis", key: "analysis" },
  { path: "/design", key: "design" },
  { path: "/method", key: "method" },
  { path: "/prototype", key: "prototype" },
  { path: "/no-such-page", key: "notfound" },
]
const SITE_PAGES = PAGES.filter((item) => item.key !== "prototype" && item.key !== "notfound")
const BLUE = new Set(["rgb(10, 116, 255)", "rgb(0, 96, 222)", "rgb(0, 79, 186)", "rgb(65, 209, 255)"])
const GRID_SEL = ".grid-4-8, .grid-6-6, .grid-2, .cols-3, .cols-4, .hero-grid, .section-head"

function waitForServer(url) {
  const started = Date.now()
  return new Promise((resolvePromise, reject) => {
    const timer = setInterval(async () => {
      try {
        const response = await fetch(url)
        if (response.ok || response.status === 404) {
          clearInterval(timer)
          resolvePromise()
        }
      } catch {
        if (Date.now() - started > 20000) {
          clearInterval(timer)
          reject(new Error("preview가 열리지 않았습니다."))
        }
      }
    }, 300)
  })
}

async function axeOf(page) {
  const result = await new AxeBuilder({ page }).analyze()
  const serious = result.violations.filter((item) => item.impact === "serious" || item.impact === "critical")
  return {
    serious: serious.map((item) => ({ id: item.id, impact: item.impact, help: item.help })),
    moderate: result.violations
      .filter((item) => item.impact === "moderate")
      .map((item) => ({ id: item.id, impact: item.impact, help: item.help })),
    other: result.violations
      .filter((item) => item.impact !== "serious" && item.impact !== "critical" && item.impact !== "moderate")
      .map((item) => ({ id: item.id, impact: item.impact, help: item.help })),
  }
}

function punctInventory(text) {
  const marks = ["·", "\"", "“", "”", "「", "[우영 작성"]
  const result = {}
  for (const mark of marks) {
    const hits = []
    let from = 0
    while (from <= text.length) {
      const index = text.indexOf(mark, from)
      if (index < 0) break
      hits.push({
        context: text.slice(Math.max(0, index - 20), Math.min(text.length, index + mark.length + 20)).replace(/\s+/g, " "),
      })
      from = index + mark.length
    }
    result[mark] = { count: hits.length, hits }
  }
  return result
}

async function closeIntro(page) {
  const close = page.getByRole("button", { name: "안내 닫기" })
  if (await close.isVisible().catch(() => false)) await close.click()
}

async function waitIdle(page) {
  await page.getByRole("button", { name: "결과 1 (키 1)" }).waitFor({ timeout: 20000 })
}

async function waitReady(page) {
  await page.waitForSelector("canvas")
  await page.getByRole("button", { name: "전체 다시 만들기" }).waitFor({ timeout: 20000 })
  await page.waitForFunction(() => {
    const button = [...document.querySelectorAll("button")].find((node) => (node.textContent || "").includes("전체 다시 만들기"))
    return Boolean(button && !button.disabled)
  }, null, { timeout: 20000 })
}

async function openLog(page) {
  const chip = page.getByRole("button", { name: /행동 기록 \d+/ })
  if ((await chip.getAttribute("aria-expanded")) !== "true") await chip.click()
}

async function openPrototype(page) {
  await page.goto(`${base}/prototype`, { waitUntil: "networkidle" })
  await page.evaluate(() => sessionStorage.clear())
  await page.reload({ waitUntil: "networkidle" })
  await waitReady(page)
}

async function shootPrototype(page, file) {
  await openPrototype(page)
  await closeIntro(page)
  await page.getByRole("button", { name: "B 부분 재생성" }).click()
  const canvas = page.locator(".stage-square canvas")
  const box = await canvas.boundingBox()
  if (!box) throw new Error("작업판이 없습니다.")
  const y = box.y + box.height * 0.18
  await page.mouse.move(box.x + box.width * 0.42, y)
  await page.mouse.down()
  await page.mouse.move(box.x + box.width * 0.58, y, { steps: 16 })
  await page.mouse.up()
  await page.getByRole("button", { name: "이 부분만 다시 만들기" }).click()
  await page.getByRole("button", { name: "결과 1 (키 1)" }).waitFor({ timeout: 20000 })
  await page.getByRole("button", { name: "결과 1 (키 1)" }).hover()
  const panel = await page.locator(".variants").boundingBox()
  if (panel) await page.mouse.move(panel.x + 20, panel.y + panel.height - 16)
  const fit = await page.evaluate(() => ({
    scrollWidth: document.documentElement.scrollWidth,
    clientWidth: document.documentElement.clientWidth,
    scrollHeight: document.documentElement.scrollHeight,
    innerHeight: window.innerHeight,
  }))
  await page.screenshot({ path: file })
  return fit
}

function stackedCells() {
  const nodes = [...document.querySelectorAll("td, th, .bar-row div, .bar-row span, .respondent-row > div, .kano-row > div")]
  const found = []
  for (const node of nodes) {
    const text = (node.innerText || "").replace(/\s+/g, " ").trim()
    if (!text) continue
    const rect = node.getBoundingClientRect()
    if (rect.width < 12 || rect.height < 24) continue
    if (rect.height > rect.width * 4) {
      found.push({ text: text.slice(0, 40), width: Math.round(rect.width), height: Math.round(rect.height) })
    }
  }
  return found
}

function r12Checks({ home }) {
  const fails = []
  const visible = (node) => {
    if (!(node instanceof Element)) return false
    const style = getComputedStyle(node)
    if (style.display === "none" || style.visibility === "hidden" || Number(style.opacity) === 0) return false
    const rect = node.getBoundingClientRect()
    return rect.width > 0 && rect.height > 0
  }
  const lineCount = (node) => {
    const range = document.createRange()
    range.selectNodeContents(node)
    const tops = []
    for (const rect of range.getClientRects()) {
      if (rect.width < 1 || rect.height < 1) continue
      if (!tops.some((top) => Math.abs(top - rect.top) < 3)) tops.push(rect.top)
    }
    return tops.length
  }
  const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT)
  while (walker.nextNode()) {
    const node = walker.currentNode
    const parent = node.parentElement
    if (!parent || !visible(parent) || parent.closest(".visually-hidden, svg, script, style")) continue
    const text = (node.textContent || "").replace(/\s+/g, " ").trim()
    if (!text || text.length > 14) continue
    const words = text.split(/\s+/).filter(Boolean).length
    const lines = lineCount(node)
    if (words > 0 && lines > words) fails.push(`wrap ${text} ${lines}/${words}`)
  }
  const visibleText = document.body.innerText || ""
  if (/[`\\]/.test(visibleText)) fails.push("backtick-or-backslash")
  for (const line of visibleText.split("\n")) {
    if (/^\s*doi/i.test(line) || /doi:/i.test(line)) continue
    if (/\d+\.\d{5,}/.test(line)) fails.push(`decimal ${line.trim().slice(0, 40)}`)
  }
  for (const link of document.querySelectorAll("a")) {
    if (!visible(link)) continue
    const color = getComputedStyle(link).color
    if (color === "rgb(0, 0, 238)" || color === "rgb(85, 26, 139)") {
      fails.push(`link ${((link.textContent || "").trim() || link.getAttribute("href") || "").slice(0, 30)} ${color}`)
    }
  }
  if (window.innerWidth <= 640) {
    const rows = [...document.querySelectorAll(".gap-row, .bar-row, .outcome-row")].filter(
      (row) => !row.classList.contains("kano-row") && !row.classList.contains("respondent-row"),
    )
    for (const row of rows) {
      const name = row.querySelector(".gap-name, .outcome-name") || row.children[0]
      const bar = row.querySelector(".gap-track, .bar-track")
      const value = row.querySelector(".gap-value, .respondent-value") || row.children[row.children.length - 1]
      if (!(name instanceof Element) || !(bar instanceof Element) || !(value instanceof Element)) continue
      const nameRange = document.createRange()
      nameRange.selectNodeContents(name)
      const nameRect = nameRange.getBoundingClientRect()
      const barRect = bar.getBoundingClientRect()
      const valueRect = value.getBoundingClientRect()
      if (nameRect.bottom > barRect.top + 1) continue
      const nameToBar = barRect.top - nameRect.bottom
      const prev = row.previousElementSibling
      if (prev && prev.matches(".gap-row, .bar-row, .outcome-row")) {
        const prevBar = prev.querySelector(".gap-track, .bar-track")
        if (prevBar) {
          const prevGap = nameRect.top - prevBar.getBoundingClientRect().bottom
          if (prevGap < nameToBar * 2) fails.push(`chart-gap ${Math.round(prevGap)}/${Math.round(nameToBar)}`)
        }
      }
      const sameLine = valueRect.bottom > barRect.top && valueRect.top < barRect.bottom
      if (!sameLine) fails.push(`chart-value ${(value.textContent || "").trim()}`)
    }
  }
  if (home) {
    const lead = document.querySelector(".hero-lead")
    const actions = document.querySelector(".hero-actions")
    if (lead && actions) {
      const gap = actions.getBoundingClientRect().top - lead.getBoundingClientRect().bottom
      if (gap < 24) fails.push(`hero-gap ${Math.round(gap)}`)
    } else fails.push("hero-gap missing")
  }
  const codeBits = [visibleText]
  for (const node of document.querySelectorAll(".chart-tip, [title], [aria-label]")) {
    codeBits.push(node.textContent || "", node.getAttribute("title") || "", node.getAttribute("aria-label") || "")
  }
  const codeHit = codeBits.join("\n").match(/H\d+_/)
  if (codeHit) fails.push(`code ${codeHit[0]}`)
  return fails
}

function countBlue() {
  const blues = new Set(["rgb(10, 116, 255)", "rgb(0, 96, 222)", "rgb(0, 79, 186)", "rgb(65, 209, 255)"])
  const main = document.querySelector("main")
  if (!main) return []
  const found = []
  for (const node of main.querySelectorAll("*")) {
    if (!(node instanceof Element)) continue
    if (node.closest("a, button, nav")) continue
    const own = [...node.childNodes]
      .filter((child) => child.nodeType === Node.TEXT_NODE)
      .map((child) => child.textContent ?? "")
      .join("")
      .replace(/\s+/g, " ")
      .trim()
    const style = getComputedStyle(node)
    const bgHit = blues.has(style.backgroundColor)
    if (!own && !bgHit) continue
    const hit =
      bgHit ||
      (own && blues.has(style.color)) ||
      (node instanceof SVGElement && (blues.has(style.fill) || blues.has(style.stroke)))
    if (!hit) continue
    found.push({
      tag: node.tagName.toLowerCase(),
      className: node.getAttribute("class") ?? "",
      text: own.slice(0, 20),
    })
  }
  return found
}

function measureGrids() {
  const band = document.querySelector(".band-inner")
  if (!(band instanceof HTMLElement)) return { violations: [{ reason: "band-inner 없음" }], boxed: 0 }
  const bandStyle = getComputedStyle(band)
  const bandRect = band.getBoundingClientRect()
  const x0 = bandRect.left + parseFloat(bandStyle.paddingLeft)
  const width = bandRect.width - parseFloat(bandStyle.paddingLeft) - parseFloat(bandStyle.paddingRight)
  const gap = getComputedStyle(document.documentElement).getPropertyValue("--col-gap").trim()
  const violations = []
  let boxed = 0
  for (const node of document.querySelectorAll(".grid-4-8, .grid-6-6, .grid-2, .cols-3, .cols-4, .hero-grid, .section-head")) {
    if (!(node instanceof HTMLElement)) continue
    const style = getComputedStyle(node)
    const cols = style.gridTemplateColumns.split(" ").filter(Boolean)
    const rect = node.getBoundingClientRect()
    const insideBox = Boolean(node.closest(".box, .dark-box"))
    if (insideBox) boxed += 1
    if (cols.length !== 12) {
      violations.push({ className: node.className, reason: "칸 수", cols: cols.length })
    }
    if (style.columnGap !== gap) {
      violations.push({ className: node.className, reason: "간격", gap: style.columnGap, expected: gap })
    }
    if (!insideBox && (Math.abs(rect.left - x0) > 1 || Math.abs(rect.width - width) > 1)) {
      violations.push({
        className: node.className,
        reason: "위치",
        left: Math.round(rect.left),
        width: Math.round(rect.width),
        x0: Math.round(x0),
        expected: Math.round(width),
      })
    }
  }
  return { violations, boxed, x0: Math.round(x0), width: Math.round(width) }
}

function r11Checks() {
  const found = []
  const visible = (node) => {
    if (!(node instanceof Element)) return false
    if (node.closest(".visually-hidden") || node.classList.contains("visually-hidden")) return false
    const style = getComputedStyle(node)
    if (style.display === "none" || style.visibility === "hidden") return false
    const rect = node.getBoundingClientRect()
    return rect.width > 0 && rect.height > 0
  }
  const labelOf = (node) => (node.getAttribute("aria-label") || node.textContent || node.className || "").trim().slice(0, 40)
  for (const node of document.querySelectorAll("a, button, summary")) {
    if (!visible(node)) continue
    if (node.scrollWidth > node.clientWidth + 1) {
      found.push({ rule: "textFit", label: labelOf(node), scroll: node.scrollWidth, client: node.clientWidth })
    }
  }
  const pseudoText = (style) => {
    const content = style.content
    return Boolean(content && content !== "none" && content !== "normal" && content !== '""' && content !== "''")
  }
  for (const node of document.querySelectorAll("summary")) {
    if (!visible(node)) continue
    const marker = getComputedStyle(node, "::marker")
    const before = getComputedStyle(node, "::before")
    const after = getComputedStyle(node, "::after")
    const list = getComputedStyle(node).listStyleType
    const markerShown = list !== "none" && marker.display !== "none" && marker.visibility !== "hidden"
    const icon = node.querySelector("svg, img, .method-mark, .item-mark, .reading-key-mark")
    if (!markerShown && !pseudoText(before) && !pseudoText(after) && !icon) {
      found.push({ rule: "summaryMark", label: labelOf(node) })
    }
  }
  return found
}

function r8Checks(kind) {
  const found = []
  const visible = (node) => {
    if (!(node instanceof Element)) return false
    const style = getComputedStyle(node)
    if (style.display === "none" || style.visibility === "hidden") return false
    const rect = node.getBoundingClientRect()
    return rect.width > 0 && rect.height > 0
  }
  const labelOf = (node) => (node.getAttribute("aria-label") || node.textContent || node.className || "").trim().slice(0, 40)

  const tapSel = kind === "prototype" ? "main button, .prototype button, .prototype .back-link" : "a.detail-link, .pill, summary, .segmented button, main button"
  for (const node of document.querySelectorAll(tapSel)) {
    if (node.closest("svg") || !visible(node)) continue
    const rect = node.getBoundingClientRect()
    if (rect.height + 0.5 < 44) found.push({ rule: "tap44", label: labelOf(node), height: Math.round(rect.height) })
  }

  for (const node of document.querySelectorAll("td a")) {
    if (!visible(node)) continue
    const rect = node.getBoundingClientRect()
    if (rect.height + 0.5 < 24) found.push({ rule: "tdLink24", label: labelOf(node), height: Math.round(rect.height) })
  }

  if (kind !== "prototype") {
    const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT)
    while (walker.nextNode()) {
      const text = walker.currentNode
      const value = text.textContent?.trim()
      const parent = text.parentElement
      if (!value || !parent || parent.closest("script, style, svg") || !visible(parent)) continue
      const size = parseFloat(getComputedStyle(parent).fontSize)
      if (size + 0.05 < 13) found.push({ rule: "font13", label: value.slice(0, 30), size })
    }
    if (window.innerWidth <= 390) {
      for (const node of document.querySelectorAll("svg text")) {
        if (!visible(node)) continue
        const height = node.getBoundingClientRect().height
        if (height + 0.05 < 11) found.push({ rule: "svg11", label: (node.textContent || "").trim().slice(0, 30), height: Number(height.toFixed(2)) })
      }
    }
    for (const node of document.querySelectorAll("p, li, .caption, .legend")) {
      if (node.closest("td, th, h1, h2, h3, h4, .metric-strip") || !visible(node)) continue
      const style = getComputedStyle(node)
      const size = parseFloat(style.fontSize)
      const rect = node.getBoundingClientRect()
      if (size > 0 && rect.width / size > 42) found.push({ rule: "line42", label: labelOf(node), em: Number((rect.width / size).toFixed(1)) })
      const line = style.lineHeight === "normal" ? size * 1.2 : parseFloat(style.lineHeight)
      if (rect.height > line * 1.4 && line / size + 0.01 < 1.45) {
        found.push({ rule: "leading", label: labelOf(node), ratio: Number((line / size).toFixed(2)) })
      }
    }
    for (const node of document.querySelectorAll("h2.en-title")) {
      if (!visible(node)) continue
      const size = parseFloat(getComputedStyle(node).fontSize)
      const height = node.getBoundingClientRect().height
      if (height > size * 1.3) found.push({ rule: "enTitle", label: labelOf(node), height: Math.round(height), size })
    }
    if (document.documentElement.scrollWidth > window.innerWidth) {
      found.push({ rule: "pageScroll", scroll: document.documentElement.scrollWidth, inner: window.innerWidth })
    }
    for (const node of document.querySelectorAll(".kano-seg")) {
      const span = node.querySelector("span")
      if (!span || getComputedStyle(span).visibility === "hidden") continue
      if (node.scrollWidth > node.clientWidth + 1) found.push({ rule: "kanoClip", label: labelOf(node) })
    }
    if (window.innerWidth <= 390) {
      for (const node of document.querySelectorAll(".chart-scroll")) {
        if (node.scrollWidth > node.clientWidth + 1) {
          found.push({ rule: "chartFit", scroll: node.scrollWidth, client: node.clientWidth })
        }
      }
    }
    if (window.innerWidth === 1440) {
      const strip = document.querySelector(".metric-strip")
      if (strip) {
        const stripWidth = strip.getBoundingClientRect().width
        if (Math.abs(stripWidth - window.innerWidth) > 1) {
          found.push({ rule: "metricWidth", width: Math.round(stripWidth), inner: window.innerWidth })
        }
        const text = strip.querySelector(".metric-strip-inner span")
        const inner = document.querySelector(".band-inner")
        if (text && inner) {
          const textLeft = text.getBoundingClientRect().left
          const innerStyle = getComputedStyle(inner)
          const contentLeft = inner.getBoundingClientRect().left + parseFloat(innerStyle.paddingLeft)
          if (Math.abs(textLeft - contentLeft) > 2) {
            found.push({ rule: "metricAlign", textLeft: Math.round(textLeft), contentLeft: Math.round(contentLeft) })
          }
        }
      }
    }
    for (const node of document.querySelectorAll("figure.figure")) {
      const margin = parseFloat(getComputedStyle(node).marginLeft)
      if (margin !== 0) found.push({ rule: "figureMargin", margin })
    }
  } else {
    for (const node of document.querySelectorAll(".prototype button")) {
      if (!visible(node) || node.querySelector("canvas, img")) continue
      const height = node.getBoundingClientRect().height
      if (height > 60) found.push({ rule: "btn60", label: labelOf(node), height: Math.round(height) })
    }
    for (const node of document.querySelectorAll("body *")) {
      if (!(node instanceof HTMLElement) || !visible(node)) continue
      const text = [...node.childNodes].filter((child) => child.nodeType === Node.TEXT_NODE).map((child) => child.textContent?.trim()).join("")
      if (!text) continue
      const style = getComputedStyle(node)
      const size = parseFloat(style.fontSize)
      const line = style.lineHeight === "normal" ? size * 1.2 : parseFloat(style.lineHeight)
      const rect = node.getBoundingClientRect()
      if (rect.width < size * 2 && rect.height > line * 3) found.push({ rule: "stackText", label: text.slice(0, 30), width: Math.round(rect.width), height: Math.round(rect.height) })
    }
  }
  return found
}

function tapViolations(kind) {
  const found = []
  const check = (node, label) => {
    if (!(node instanceof HTMLElement)) return
    const style = getComputedStyle(node)
    if (style.display === "none" || style.visibility === "hidden") return
    const rect = node.getBoundingClientRect()
    if (rect.width === 0 && rect.height === 0) return
    if (node.classList.contains("skip-link") && rect.bottom < 0) return
    if (rect.width + 0.5 < 44 || rect.height + 0.5 < 44) {
      found.push({ label, width: Math.round(rect.width), height: Math.round(rect.height) })
    }
  }
  if (kind === "site") {
    for (const node of document.querySelectorAll(".site-header a, .site-header button, .subnav a, .pill, .more-card, .output-card, .back-top")) {
      check(node, node.getAttribute("aria-label") || node.textContent?.trim().slice(0, 20) || node.className)
    }
  } else {
    for (const node of document.querySelectorAll(".prototype button, .prototype select, .prototype label.fail-toggle")) {
      check(node, node.getAttribute("aria-label") || node.textContent?.trim().slice(0, 20) || node.className)
    }
  }
  return found
}

async function revealImages(page) {
  await page.evaluate(async () => {
    const pause = (ms) => new Promise((resolve) => setTimeout(resolve, ms))
    const step = Math.max(1, window.innerHeight)
    let y = 0
    while (y < document.documentElement.scrollHeight) {
      window.scrollTo(0, y)
      await pause(80)
      y += step
    }
    window.scrollTo(0, document.documentElement.scrollHeight)
    await pause(80)
    await Promise.all(
      [...document.images].map((img) =>
        img.complete
          ? Promise.resolve()
          : new Promise((resolve) => {
              img.addEventListener("load", resolve, { once: true })
              img.addEventListener("error", resolve, { once: true })
            }),
      ),
    )
    window.scrollTo(0, 0)
  })
}

async function oldGridCount() {
  const root = resolve(webRoot, "src")
  const hits = []
  async function walk(dir) {
    for (const entry of await readdir(dir, { withFileTypes: true })) {
      const path = resolve(dir, entry.name)
      if (entry.isDirectory()) await walk(path)
      else if (/\.(tsx|ts|css)$/.test(entry.name)) {
        const text = await readFile(path, "utf8")
        if (/grid-7-5|grid-5-7|grid-8-4/.test(text)) hits.push(path)
      }
    }
  }
  await walk(root)
  return hits
}

const report = {
  console: {},
  external: {},
  overflow: {},
  missing: {},
  braces: {},
  landmarks: {},
  stacked: {},
  height: {},
  metricsScroll: { missing: true, scroll: 0, client: 0 },
  axe: {},
  font: {},
  prototypeFit: {},
  blue: { count: 0, items: [] },
  grid: {},
  taps: {},
  r8: {},
  r12: {},
  nav: {},
  loading: {},
  perf: {},
  prototype: {},
  oldGrid: [],
}
let preview

if (ownPreview) {
  preview = spawn(process.execPath, [resolve(webRoot, "node_modules/vite/bin/vite.js"), "preview", "--port", "4173", "--strictPort", "--host", "127.0.0.1"], {
    cwd: webRoot,
    stdio: "ignore",
  })
  await waitForServer(base)
}

const browser = await chromium.launch()
const context = await browser.newContext()
try {
  const page = await context.newPage()
  const consoleErrors = []
  const external = []
  page.on("console", (message) => {
    if (message.type() === "error") consoleErrors.push(message.text())
  })
  page.on("pageerror", (error) => consoleErrors.push(String(error)))
  const origin = new URL(base).origin
  page.on("request", (request) => {
    const target = new URL(request.url())
    if (target.origin !== origin && !request.url().startsWith("data:")) external.push(request.url())
  })

  const screenDir = resolve(webRoot, "out/screens")
  await mkdir(screenDir, { recursive: true })
  for (const name of await readdir(screenDir)) {
    if (name.startsWith("sec_")) await rm(resolve(screenDir, name), { force: true })
  }

  for (const item of PAGES) {
    for (const view of [
      { width: 1440, height: 900, tag: "1440" },
      { width: 390, height: 844, tag: "390" },
    ]) {
      consoleErrors.splice(0)
      external.splice(0)
      await page.setViewportSize({ width: view.width, height: view.height })
      const response = await page.goto(`${base}${item.path}`, { waitUntil: "networkidle" })
      if (item.key === "prototype") await closeIntro(page)
      const slot = `${item.key}${view.tag}`
      const pageErrors = consoleErrors.splice(0)
      report.console[slot] =
        item.key === "notfound" && response && response.status() === 404
          ? pageErrors.filter((text) => !text.includes("404"))
          : pageErrors
      report.external[slot] = external.splice(0)
      const text = await page.locator("body").innerText()
      report.missing[slot] = text.includes("[숫자 없음")
      report.braces[slot] = text.includes("{{")
      report.landmarks[slot] = await page.evaluate(() => ({
        h1: document.querySelectorAll("h1").length,
        main: document.querySelectorAll("main").length,
      }))
      report.stacked[slot] = await page.evaluate(stackedCells)
      report.height[slot] = await page.evaluate(() => document.documentElement.scrollHeight)
      if (view.tag === "390") {
        report.overflow[slot] = await page.evaluate(() => document.documentElement.scrollWidth)
      }
      report.axe[slot] = await axeOf(page)
    }
  }

  report.r11 = {}
  const r11Views = [
    { width: 1440, height: 900, tag: "1440" },
    { width: 768, height: 1024, tag: "768" },
    { width: 390, height: 844, tag: "390" },
  ]
  for (const item of PAGES) {
    for (const view of r11Views) {
      await page.setViewportSize({ width: view.width, height: view.height })
      await page.goto(`${base}${item.path}`, { waitUntil: "networkidle" })
      if (item.key === "prototype") await closeIntro(page)
      report.r11[`${item.key}${view.tag}`] = await page.evaluate(r11Checks)
    }
  }

  const r8Views = {
    site: [
      { width: 1440, height: 900, tag: "1440" },
      { width: 390, height: 844, tag: "390" },
    ],
    prototype: [
      { width: 1440, height: 900, tag: "1440" },
      { width: 768, height: 1024, tag: "768" },
      { width: 390, height: 844, tag: "390" },
    ],
  }
  for (const item of [...SITE_PAGES, { path: "/prototype", key: "prototype" }]) {
    const views = item.key === "prototype" ? r8Views.prototype : r8Views.site
    for (const view of views) {
      await page.setViewportSize({ width: view.width, height: view.height })
      await page.goto(`${base}${item.path}`, { waitUntil: "networkidle" })
      if (item.key === "prototype") await closeIntro(page)
      const kind = item.key === "prototype" ? "prototype" : "site"
      report.r8[`${item.key}${view.tag}`] = await page.evaluate(r8Checks, kind)
      await page.evaluate(() => {
        for (const node of document.querySelectorAll("details")) node.open = true
      })
      report.r8[`${item.key}${view.tag}open`] = await page.evaluate(r8Checks, kind)
    }
  }

  const r12Views = [
    { width: 1440, height: 900, tag: "1440" },
    { width: 390, height: 844, tag: "390" },
    { width: 375, height: 800, tag: "375" },
  ]
  for (const item of [...SITE_PAGES, { path: "/prototype", key: "prototype" }]) {
    for (const view of r12Views) {
      await page.setViewportSize({ width: view.width, height: view.height })
      await page.goto(`${base}${item.path}`, { waitUntil: "networkidle" })
      if (item.key === "prototype") await closeIntro(page)
      await page.evaluate(() => {
        for (const node of document.querySelectorAll("details")) node.open = true
      })
      report.r12[`${item.key}${view.tag}`] = await page.evaluate(r12Checks, { home: item.key === "home" })
    }
  }

  await page.setViewportSize({ width: 1440, height: 900 })
  await page.goto(`${base}/`, { waitUntil: "networkidle" })
  report.blue.items = await page.evaluate(countBlue)
  report.blue.count = report.blue.items.length
  report.font.hero = await page.locator(".hero-title").first().evaluate((node) => getComputedStyle(node).fontFamily)
  await revealImages(page)
  await page.screenshot({ path: resolve(screenDir, "home_1440.png"), fullPage: true })

  await page.goto(`${base}/analysis`, { waitUntil: "networkidle" })
  report.font.section = await page.locator(".en-title").first().evaluate((node) => getComputedStyle(node).fontFamily)
  await revealImages(page)
  await page.screenshot({ path: resolve(screenDir, "analysis_1440.png"), fullPage: true })

  await page.goto(`${base}/design`, { waitUntil: "networkidle" })
  report.metricsScroll = await page.evaluate(() => {
    const wrap = document.querySelector('[aria-label="합성 사용 기록으로 계산한 지표"]')
    if (!(wrap instanceof HTMLElement)) return { missing: true, scroll: 0, client: 0 }
    return { missing: false, scroll: wrap.scrollWidth, client: wrap.clientWidth }
  })
  await revealImages(page)
  await page.screenshot({ path: resolve(screenDir, "design_1440.png"), fullPage: true })

  for (const item of SITE_PAGES) {
    await page.goto(`${base}${item.path}`, { waitUntil: "networkidle" })
    report.grid[item.key] = await page.evaluate(measureGrids)
    report.taps[`${item.key}1440`] = await page.evaluate(tapViolations, "site")
    if (item.key === "role") {
      await revealImages(page)
      await page.screenshot({ path: resolve(screenDir, "role_1440.png"), fullPage: true })
    }
    if (item.key === "method") {
      await revealImages(page)
      await page.screenshot({ path: resolve(screenDir, "method_1440.png"), fullPage: true })
    }
  }

  await page.setViewportSize({ width: 390, height: 844 })
  await page.goto(`${base}/`, { waitUntil: "networkidle" })
  await revealImages(page)
  await page.screenshot({ path: resolve(screenDir, "home_390.png"), fullPage: true })
  for (const item of SITE_PAGES) {
    await page.goto(`${base}${item.path}`, { waitUntil: "networkidle" })
    report.taps[`${item.key}390`] = await page.evaluate(tapViolations, "site")
  }

  await page.setViewportSize({ width: 1440, height: 900 })
  await page.goto(`${base}/analysis`, { waitUntil: "networkidle" })
  await page.locator("#kano").scrollIntoViewIfNeeded()
  await page.waitForTimeout(400)
  const beforeReload = await page.evaluate(() => window.scrollY)
  await page.reload({ waitUntil: "networkidle" })
  await page.waitForTimeout(1600)
  const afterReload = await page.evaluate(() => window.scrollY)
  report.nav.reload = { before: beforeReload, after: afterReload, diff: Math.abs(afterReload - beforeReload) }

  await page.goto(`${base}/design#prototype`, { waitUntil: "networkidle" })
  await page.waitForTimeout(600)
  const protoLink = page.locator("#prototype").getByRole("link", { name: "시제품 써 보기" })
  await protoLink.scrollIntoViewIfNeeded()
  await page.waitForTimeout(200)
  const beforeProto = await page.evaluate(() => window.scrollY)
  await protoLink.click()
  await page.waitForURL("**/prototype")
  await page.goBack()
  await page.waitForTimeout(1600)
  const afterBack = await page.evaluate(() => window.scrollY)
  report.nav.back = { before: beforeProto, after: afterBack, diff: Math.abs(afterBack - beforeProto), url: page.url() }

  report.nav.hashes = {}
  for (const [path, id] of [
    ["/design#prototype", "prototype"],
    ["/method#sources", "sources"],
    ["/analysis#voices", "voices"],
  ]) {
    await page.goto(`${base}${path}`, { waitUntil: "networkidle" })
    await page.waitForTimeout(1600)
    report.nav.hashes[path] = await page.evaluate((sel) => {
      const node = document.querySelector(sel)
      return node ? Math.round(node.getBoundingClientRect().top) : null
    }, `#${id}`)
  }

  await page.goto(`${base}/#kano`, { waitUntil: "networkidle" })
  await page.waitForTimeout(800)
  report.nav.legacyKano = await page.evaluate(() => {
    const node = document.querySelector("#kano")
    return {
      url: location.pathname + location.hash,
      top: node ? Math.round(node.getBoundingClientRect().top) : null,
    }
  })

  await page.goto(`${base}/#survey`, { waitUntil: "networkidle" })
  await page.waitForTimeout(300)
  report.nav.legacySurvey = page.url().replace(base, "")

  await page.goto(`${base}/role#experience`, { waitUntil: "networkidle" })
  await page.waitForTimeout(300)
  report.nav.experience = await page.evaluate(() => {
    const node = document.querySelector("#experience")
    const details = node?.closest("details")
    const rect = node?.getBoundingClientRect()
    return {
      open: details instanceof HTMLDetailsElement ? details.open : false,
      inView: Boolean(rect && rect.bottom > 0 && rect.top < window.innerHeight),
    }
  })

  const missingPage = await page.goto(`${base}/no-such-page`, { waitUntil: "networkidle" })
  report.nav.notFound = await page.locator("h1").innerText()
  report.nav.notFoundStatus = missingPage ? missingPage.status() : null
  await revealImages(page)
  await page.screenshot({ path: resolve(screenDir, "notfound_1440.png"), fullPage: true })

  const delayContext = await browser.newContext()
  const delayPage = await delayContext.newPage()
  await delayPage.route("**/data/results.json", async (route) => {
    await new Promise((resolveDelay) => setTimeout(resolveDelay, 1500))
    await route.continue()
  })
  const delayStarted = Date.now()
  const delayNav = delayPage.goto(`${base}/`, { waitUntil: "domcontentloaded" })
  await delayPage.waitForTimeout(200)
  const at200 = await delayPage.locator('[role="status"]').count()
  await delayPage.waitForTimeout(Math.max(0, 900 - (Date.now() - delayStarted)))
  const at900 = await delayPage.locator('[role="status"]').count()
  const headerAt900 = await delayPage.locator(".site-header").count()
  await delayNav
  await delayPage.waitForSelector("h1.hero-title", { timeout: 10000 })
  const afterLoad = await delayPage.locator('[role="status"]').count()
  report.loading.delayed = { at200, at900, headerAt900, afterLoad }
  await delayContext.close()

  const normalContext = await browser.newContext()
  await normalContext.addInitScript(() => {
    window.__skelSeen = false
    const watch = () => {
      if (document.querySelector('[role="status"]')) window.__skelSeen = true
    }
    const observer = new MutationObserver(watch)
    observer.observe(document.documentElement, { childList: true, subtree: true })
    watch()
  })
  const normalPage = await normalContext.newPage()
  await normalPage.goto(`${base}/`, { waitUntil: "networkidle" })
  report.loading.normalSeen = await normalPage.evaluate(() => window.__skelSeen === true)
  report.loading.local = local
  await normalContext.close()

  const perfContext = await browser.newContext()
  await perfContext.addInitScript(() => {
    window.__perf = { cls: 0, lcp: 0, fcp: 0 }
    new PerformanceObserver((list) => {
      for (const entry of list.getEntries()) {
        if (!entry.hadRecentInput) window.__perf.cls += entry.value
      }
    }).observe({ type: "layout-shift", buffered: true })
    new PerformanceObserver((list) => {
      const entries = list.getEntries()
      const last = entries[entries.length - 1]
      if (last) window.__perf.lcp = last.startTime
    }).observe({ type: "largest-contentful-paint", buffered: true })
    new PerformanceObserver((list) => {
      for (const entry of list.getEntries()) {
        if (entry.name === "first-contentful-paint") window.__perf.fcp = entry.startTime
      }
    }).observe({ type: "paint", buffered: true })
  })
  const perfPage = await perfContext.newPage()
  await perfPage.setViewportSize({ width: 1440, height: 900 })
  await perfPage.goto(`${base}/`, { waitUntil: "networkidle" })
  await perfPage.waitForTimeout(500)
  report.perf = await perfPage.evaluate(() => window.__perf)
  await perfContext.close()

  consoleErrors.splice(0)
  external.splice(0)
  await page.setViewportSize({ width: 1280, height: 720 })
  await page.goto(`${base}/prototype`, { waitUntil: "networkidle" })
  await page.evaluate(() => {
    sessionStorage.clear()
    localStorage.removeItem("prototype_help_seen")
  })
  await page.reload({ waitUntil: "networkidle" })
  await waitReady(page)
  const help = page.getByRole("button", { name: "안내 닫기" })
  report.prototype.helpVisible = await help.isVisible()
  report.prototype.generateEnabled = await page.getByRole("button", { name: "전체 다시 만들기" }).isEnabled()
  await page.getByRole("button", { name: "B 부분 재생성" }).click()
  report.prototype.nonModal = await page.getByRole("button", { name: "B 부분 재생성" }).getAttribute("aria-pressed")
  await closeIntro(page)
  report.prototype.undoDisabled = await page.getByRole("button", { name: "되돌리기 (Ctrl+Z)" }).isDisabled()
  report.prototype.redoDisabled = await page.getByRole("button", { name: "다시하기 (Ctrl+Y)" }).isDisabled()
  report.prototype.regionDisabled = (await page.getByRole("button", { name: "이 부분만 다시 만들기" }).count()) === 0
  report.prototype.maskHint = await page.getByText("고칠 부위를 브러시로 칠해 보세요").isVisible()
  report.console.prototype = consoleErrors.splice(0)
  report.external.prototype = external.splice(0)
  const prototypeText = await page.locator("body").innerText()
  report.missing.prototype = prototypeText.includes("[숫자 없음")
  report.braces.prototype = prototypeText.includes("{{")
  report.landmarks.prototype = await page.evaluate(() => ({
    h1: document.querySelectorAll("h1").length,
    main: document.querySelectorAll("main").length,
  }))
  report.axe.prototype = await axeOf(page)
  report.taps.prototype1280 = await page.evaluate(tapViolations, "prototype")
  await page.screenshot({ path: resolve(screenDir, "prototype_1280.png") })

  await openLog(page)
  await page.getByLabel("대기 시간").selectOption("5")
  const logBeforeCancel = await page.getByRole("button", { name: /행동 기록 \d+/ }).innerText()
  await page.getByRole("button", { name: "전체 다시 만들기" }).click()
  await page.waitForTimeout(300)
  report.prototype.cancelVisible = await page.getByRole("button", { name: "취소 (Esc)" }).isVisible()
  report.prototype.skeletons = await page.locator(".variant.skeleton").count()
  await page.keyboard.press("Escape")
  await page.waitForTimeout(100)
  report.prototype.cancelStatus = await page.locator(".status").innerText()
  report.prototype.logAfterCancel = await page.getByRole("button", { name: /행동 기록 \d+/ }).innerText()
  report.prototype.logBeforeCancel = logBeforeCancel

  await openLog(page)
  await page.getByLabel("대기 시간").selectOption("normal")
  await page.getByRole("button", { name: "전체 다시 만들기" }).click()
  await waitIdle(page)
  const logBeforeReload = await page.getByRole("button", { name: /행동 기록 \d+/ }).innerText()
  await page.waitForTimeout(500)
  await page.reload({ waitUntil: "networkidle" })
  await waitReady(page)
  await page.getByText("이전 기록과 설정을 불러왔습니다").waitFor({ timeout: 5000 })
  const beforeReloadCount = logCount(logBeforeReload)
  await page.waitForFunction((expected) => {
    const text = document.body.innerText
    const match = text.match(/행동 기록 (\d+)/)
    return Boolean(match && Number(match[1]) === expected)
  }, beforeReloadCount + 1, { timeout: 5000 })
  const logAfterReload = await page.getByRole("button", { name: /행동 기록 \d+/ }).innerText()
  report.prototype.logBeforeReload = logBeforeReload
  report.prototype.logAfterReload = logAfterReload

  const fitDir = resolve(webRoot, "out/check")
  await mkdir(fitDir, { recursive: true })
  await page.setViewportSize({ width: 1280, height: 720 })
  report.prototypeFit["1280x720"] = await shootPrototype(page, resolve(fitDir, "proto-1280x720.png"))
  await page.setViewportSize({ width: 1024, height: 768 })
  report.prototypeFit["1024x768"] = await shootPrototype(page, resolve(fitDir, "proto-1024x768.png"))

  await rm(resolve(screenDir, "home_1280.png"), { force: true })
  await rm(resolve(screenDir, "results_1280.png"), { force: true })

  report.punct = {}
  await page.setViewportSize({ width: 1440, height: 900 })
  for (const item of PAGES) {
    await page.goto(`${base}${item.path}`, { waitUntil: "networkidle" })
    if (item.key === "prototype") await closeIntro(page)
    await page.evaluate(() => {
      for (const node of document.querySelectorAll("details")) node.open = true
    })
    const text = await page.locator("body").innerText()
    report.punct[item.path] = punctInventory(text)
  }
} finally {
  await browser.close()
  if (preview) preview.kill()
}

report.oldGrid = await oldGridCount()

const checkDir = resolve(webRoot, "out/check")
await mkdir(checkDir, { recursive: true })
await writeFile(resolve(checkDir, "report.json"), JSON.stringify(report, null, 2))

function logCount(text) {
  const match = String(text).match(/(\d+)/)
  return match ? Number(match[1]) : NaN
}

const pageFails = []
for (const item of PAGES) {
  for (const tag of ["1440", "390"]) {
    const slot = `${item.key}${tag}`
    if (report.console[slot]?.length) pageFails.push(`console ${slot}`)
    if (report.external[slot]?.length) pageFails.push(`external ${slot}`)
    if (report.missing[slot]) pageFails.push(`missing ${slot}`)
    if (report.braces[slot]) pageFails.push(`braces ${slot}`)
    if (report.landmarks[slot]?.h1 !== 1 || report.landmarks[slot]?.main !== 1) pageFails.push(`landmark ${slot}`)
    if (report.axe[slot]?.serious.length || report.axe[slot]?.moderate.length) pageFails.push(`axe ${slot}`)
    if (report.stacked[slot]?.length) pageFails.push(`stacked ${slot}`)
    if (tag === "390" && report.overflow[slot] > 390) pageFails.push(`overflow ${slot}`)
  }
}

const failed = [
  ...pageFails,
  report.height.home1440 > 12000,
  report.height.home390 > 26000,
  report.blue.count < 1 || report.blue.count > 4,
  ...SITE_PAGES.map((item) => report.grid[item.key]?.violations.length),
  report.oldGrid.length,
  ...Object.values(report.taps).map((items) => items.length),
  report.nav.reload.diff > 8,
  report.nav.back.diff > 8,
  ...Object.values(report.nav.hashes ?? {}).map((top) => top == null || top < 116 || top > 132),
  report.nav.legacyKano.url !== "/analysis#kano",
  report.nav.legacyKano.top == null || report.nav.legacyKano.top < 0 || report.nav.legacyKano.top > 200,
  report.nav.legacySurvey !== "/method#survey",
  !report.nav.experience.open || !report.nav.experience.inView,
  report.nav.notFound !== "없는 주소입니다",
  report.loading.delayed.at200 !== 0,
  report.loading.delayed.at900 < 1,
  report.loading.delayed.headerAt900 < 1,
  report.loading.delayed.afterLoad !== 0,
  local && report.loading.normalSeen,
  report.perf.cls > 0.05,
  !report.prototype.helpVisible,
  !report.prototype.generateEnabled,
  report.prototype.nonModal !== "true",
  !report.prototype.undoDisabled,
  !report.prototype.redoDisabled,
  !report.prototype.regionDisabled,
  !report.prototype.maskHint,
  !report.prototype.cancelVisible,
  report.prototype.skeletons !== 3,
  !String(report.prototype.cancelStatus).includes("취소"),
  report.prototype.logAfterCancel !== report.prototype.logBeforeCancel,
  logCount(report.prototype.logAfterReload) !== logCount(report.prototype.logBeforeReload) + 1,
  report.metricsScroll.missing,
  report.metricsScroll.scroll > report.metricsScroll.client + 1,
  report.axe.prototype?.serious.length,
  report.axe.prototype?.moderate.length,
  report.landmarks.prototype?.main !== 1,
  !report.font.hero.includes("Pretendard"),
  !report.font.section.includes("Archivo"),
  report.prototypeFit["1280x720"].scrollHeight > report.prototypeFit["1280x720"].innerHeight,
  report.prototypeFit["1024x768"].scrollHeight > report.prototypeFit["1024x768"].innerHeight,
  report.console.prototype?.length,
  report.external.prototype?.length,
  ...Object.values(report.r8).map((items) => items.length),
  ...Object.values(report.r11 ?? {}).map((items) => items.length),
  ...Object.values(report.r12 ?? {}).map((items) => items.length),
  ...Object.values(report.punct ?? {}).map((item) => item["[우영 작성"]?.count),
].some(Boolean)

console.log(JSON.stringify(report, null, 2))
console.log("R9 문장 부호")
for (const [path, item] of Object.entries(report.punct ?? {})) {
  const counts = Object.fromEntries(Object.entries(item).map(([mark, value]) => [mark, value.count]))
  console.log(path, JSON.stringify(counts))
  for (const hit of item["·"]?.hits ?? []) console.log("  ·", hit.context)
  for (const mark of ["\"", "“", "”", "「", "[우영 작성"]) {
    for (const hit of item[mark]?.hits ?? []) console.log(`  ${mark}`, hit.context)
  }
}
if (failed) {
  const r8Fails = Object.entries(report.r8)
    .filter(([, items]) => items.length)
    .map(([slot, items]) => `${slot}:${items.length}`)
  const leftover = Object.entries(report.punct ?? {})
    .filter(([, item]) => item["[우영 작성"]?.count)
    .map(([path, item]) => `${path}:${item["[우영 작성"].count}`)
  console.error("실패:", pageFails.join(", ") || "개별 항목")
  if (r8Fails.length) console.error("R8 위반:", JSON.stringify(report.r8, null, 2))
  const r11Fails = Object.entries(report.r11 ?? {})
    .filter(([, items]) => items.length)
    .map(([slot, items]) => `${slot}:${items.length}`)
  if (r11Fails.length) console.error("R11 위반:", JSON.stringify(report.r11, null, 2))
  const r12Fails = Object.entries(report.r12 ?? {})
    .filter(([, items]) => items.length)
    .map(([slot, items]) => `${slot}:${items.length}`)
  if (r12Fails.length) console.error("R12 위반:", JSON.stringify(report.r12, null, 2))
  if (leftover.length) console.error("[우영 작성 남음:", leftover.join(", "))
  process.exit(1)
}
