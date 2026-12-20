import { readdir, readFile } from "node:fs/promises"
import { dirname, resolve } from "node:path"
import { fileURLToPath } from "node:url"

const contentDir = resolve(dirname(fileURLToPath(import.meta.url)), "../content")
const names = (await readdir(contentDir)).filter((name) => name.endsWith(".md"))
let count = 0
for (const name of names) {
  const text = await readFile(resolve(contentDir, name), "utf8")
  text.split(/\r?\n/).forEach((line, index) => {
    const found = line.match(/\[우영 작성[^\]]*\]/g)
    if (!found) return
    count += found.length
    console.log(`${name}:${index + 1} ${found.length}개`)
  })
}
console.log(`남은 [우영 작성] ${count}개`)
