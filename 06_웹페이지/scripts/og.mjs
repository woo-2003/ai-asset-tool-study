import { spawn } from "node:child_process"
import { dirname, resolve } from "node:path"
import { fileURLToPath } from "node:url"
import { chromium } from "playwright"

const webRoot = resolve(dirname(fileURLToPath(import.meta.url)), "..")
const base = "http://127.0.0.1:4175"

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

const preview = spawn(process.execPath, [resolve(webRoot, "node_modules/vite/bin/vite.js"), "preview", "--port", "4175", "--strictPort", "--host", "127.0.0.1"], {
  cwd: webRoot,
  stdio: "ignore",
})

try {
  await waitForServer(base)
  const browser = await chromium.launch()
  const context = await browser.newContext({ viewport: { width: 1200, height: 900 } })
  const page = await context.newPage()
  await page.goto(`${base}/`, { waitUntil: "networkidle" })
  const box = await page.locator("#top").boundingBox()
  if (!box) throw new Error("첫 화면이 없습니다.")
  await page.screenshot({
    path: resolve(webRoot, "public/og.png"),
    clip: { x: 0, y: box.y, width: 1200, height: 630 },
  })
  await browser.close()
} finally {
  preview.kill()
}
