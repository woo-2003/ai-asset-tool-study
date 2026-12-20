import { spawn } from "node:child_process"
import { copyFile, mkdir } from "node:fs/promises"
import { dirname, resolve } from "node:path"
import { fileURLToPath } from "node:url"
import { chromium } from "playwright"

const webRoot = resolve(dirname(fileURLToPath(import.meta.url)), "..")
const repoRoot = resolve(webRoot, "..")
const screenDir = resolve(repoRoot, "05_프로토타입/out/screens")
const publicScreenDir = resolve(webRoot, "public/data/screens")
const base = "http://127.0.0.1:4176"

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

async function closeIntro(page) {
  const close = page.getByRole("button", { name: "안내 닫기" })
  if (await close.isVisible().catch(() => false)) await close.click()
}

async function openScene(page) {
  await page.goto(`${base}/prototype`, { waitUntil: "networkidle" })
  await page.evaluate(() => sessionStorage.clear())
  await page.reload({ waitUntil: "networkidle" })
  await page.waitForSelector("canvas")
  await page.getByRole("button", { name: "전체 다시 만들기" }).waitFor({ timeout: 20000 })
  await page.waitForFunction(() => {
    const button = [...document.querySelectorAll("button")].find((node) => (node.textContent || "").includes("전체 다시 만들기"))
    return Boolean(button && !button.disabled)
  }, null, { timeout: 20000 })
  await closeIntro(page)
  await page.getByRole("button", { name: "B 부분 재생성" }).click()
  const canvas = page.locator(".stage-square canvas")
  const box = await canvas.boundingBox()
  if (!box) throw new Error("작업판이 없습니다.")
  const y = box.y + box.height * (48 / 1024)
  await page.mouse.move(box.x + box.width * (450 / 1024), y)
  await page.mouse.down()
  await page.mouse.move(box.x + box.width * (570 / 1024), y, { steps: 16 })
  await page.mouse.up()
  await page.getByRole("button", { name: "이 부분만 다시 만들기" }).click()
  await page.getByRole("button", { name: "결과 1 (키 1)" }).waitFor({ timeout: 20000 })
  await page.getByRole("button", { name: "결과 1 (키 1)" }).hover()
}

async function saveScreen(name) {
  await copyFile(resolve(screenDir, name), resolve(publicScreenDir, name))
}

const preview = spawn(process.execPath, [resolve(webRoot, "node_modules/vite/bin/vite.js"), "preview", "--port", "4176", "--strictPort", "--host", "127.0.0.1"], {
  cwd: webRoot,
  stdio: "ignore",
})

try {
  await waitForServer(base)
  await mkdir(screenDir, { recursive: true })
  await mkdir(publicScreenDir, { recursive: true })
  const browser = await chromium.launch()

  const proto = await browser.newPage({ viewport: { width: 1280, height: 720 } })
  await openScene(proto)
  await proto.screenshot({ path: resolve(screenDir, "1280x720.png") })
  await saveScreen("1280x720.png")

  await proto.setViewportSize({ width: 1024, height: 768 })
  await openScene(proto)
  await proto.screenshot({ path: resolve(screenDir, "1024x768.png") })
  await saveScreen("1024x768.png")
  await proto.close()

  const hero = await browser.newPage({ viewport: { width: 1280, height: 720 }, deviceScaleFactor: 2 })
  await openScene(hero)
  await hero.screenshot({
    path: resolve(screenDir, "hero_workspace.png"),
    clip: { x: 64, y: 76, width: 1216, height: 592 },
  })
  await saveScreen("hero_workspace.png")
  await hero.close()

  const home = await browser.newPage({ viewport: { width: 1200, height: 900 } })
  await home.goto(`${base}/`, { waitUntil: "networkidle" })
  const boxes = await home.evaluate(() => {
    const lead = document.querySelector(".hero-lead").getBoundingClientRect()
    const actions = document.querySelector(".hero-actions").getBoundingClientRect()
    const top = document.querySelector("#top").getBoundingClientRect()
    const overlap = !(actions.top >= lead.bottom || actions.bottom <= lead.top || actions.left >= lead.right || actions.right <= lead.left)
    return {
      leadBottom: lead.bottom,
      actionsTop: actions.top,
      gap: actions.top - lead.bottom,
      overlap,
      clipY: top.top,
    }
  })
  if (boxes.overlap || boxes.gap < 24) {
    throw new Error(`버튼과 소개 문단이 겹치거나 간격이 부족합니다. gap=${boxes.gap}`)
  }
  console.log(`og gap ${Math.round(boxes.gap)} overlap ${boxes.overlap}`)
  await home.screenshot({
    path: resolve(webRoot, "public/og.png"),
    clip: { x: 0, y: boxes.clipY, width: 1200, height: 630 },
  })
  await home.close()
  await browser.close()
} finally {
  preview.kill()
}
