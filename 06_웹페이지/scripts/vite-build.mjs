import { spawn } from "node:child_process"
import { copyFile, cp, mkdir, rm, symlink } from "node:fs/promises"
import { tmpdir } from "node:os"
import { dirname, join, resolve, sep } from "node:path"
import { fileURLToPath } from "node:url"

const webRoot = resolve(dirname(fileURLToPath(import.meta.url)), "..")
const repoRoot = resolve(webRoot, "..")

function run(command, args, cwd) {
  return new Promise((done, reject) => {
    const child = spawn(command, args, { cwd, stdio: "inherit", shell: false })
    child.on("exit", (code) => {
      if (code === 0) done()
      else reject(new Error(`${command} ${args.join(" ")} 종료 코드 ${code}`))
    })
  })
}

const viteArgs = [resolve(webRoot, "node_modules/vite/bin/vite.js"), "build"]

if (/^[\u0000-\u007F]*$/.test(webRoot)) {
  await run(process.execPath, viteArgs, webRoot)
} else {
  // Vite 8의 Rolldown이 한글이 섞인 프로젝트 경로에서 HTML 빌드 중 죽는다.
  // 파일은 ASCII 경로로 복사한 뒤 빌드하고 dist만 원래 폴더로 되돌린다.
  const buildRoot = join(tmpdir(), "nexon-portfolio-build")
  const dest = join(buildRoot, "06_web")
  await rm(buildRoot, { recursive: true, force: true })
  await cp(webRoot, dest, {
    recursive: true,
    filter(src) {
      const rel = src.slice(webRoot.length)
      return !["node_modules", "dist", "out"].some((name) => rel === `${sep}${name}` || rel.startsWith(`${sep}${name}${sep}`))
    },
  })
  await symlink(join(webRoot, "node_modules"), join(dest, "node_modules"), "junction")
  const schemaDir = join(buildRoot, "05_프로토타입")
  await mkdir(schemaDir, { recursive: true })
  await copyFile(join(repoRoot, "05_프로토타입", "events.schema.json"), join(schemaDir, "events.schema.json"))
  await run(process.execPath, viteArgs, dest)
  await rm(join(webRoot, "dist"), { recursive: true, force: true })
  await cp(join(dest, "dist"), join(webRoot, "dist"), { recursive: true })
}

await copyFile(join(webRoot, "dist", "index.html"), join(webRoot, "dist", "404.html"))
