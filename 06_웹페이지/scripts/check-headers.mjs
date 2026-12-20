const base = process.env.BASE_URL ?? "http://127.0.0.1:4173"
const local = !process.env.BASE_URL || /localhost|127\.0\.0\.1/.test(base)

if (local) {
  console.log("로컬 생략")
  process.exit(0)
}

const rows = []

function header(response, name) {
  return response.headers.get(name) ?? ""
}

async function request(path, redirect = "follow") {
  return fetch(`${base}${path}`, { redirect, cache: "no-store" })
}

function add(name, ok, detail) {
  rows.push({ name, ok, detail })
}

const htmlPaths = ["/", "/role", "/analysis", "/design", "/method", "/prototype"]
for (const path of htmlPaths) {
  const response = await request(path)
  const type = header(response, "content-type")
  const cache = header(response, "cache-control")
  add(path, response.status === 200 && type.includes("text/html") && cache.includes("no-cache"), {
    status: response.status,
    type,
    cache,
  })
}

const missing = await request("/no-such-page")
add("/no-such-page", missing.status === 404 && header(missing, "content-type").includes("text/html"), {
  status: missing.status,
  type: header(missing, "content-type"),
})

const slash = await request("/design/", "manual")
const location = header(slash, "location")
add("/design/", (slash.status === 301 || slash.status === 302) && new URL(location, base).pathname === "/design", {
  status: slash.status,
  location,
})

const home = await request("/")
const html = await home.text()
const asset = html.match(/\/assets\/index-[^"']+\.js/)?.[0]
if (!asset) {
  add("현재 index js", false, { reason: "index html에서 자산 경로를 찾지 못함" })
} else {
  const current = await request(asset)
  add(asset, current.status === 200 && header(current, "cache-control").includes("immutable"), {
    status: current.status,
    cache: header(current, "cache-control"),
  })
}

const old = await request("/assets/index-OLD00000.js")
add("/assets/index-OLD00000.js", old.status === 404, {
  status: old.status,
  type: header(old, "content-type"),
})

const data = await request("/data/results.json")
add("/data/results.json", data.status === 200 && header(data, "cache-control").includes("no-cache"), {
  status: data.status,
  cache: header(data, "cache-control"),
})

console.log(JSON.stringify(rows, null, 2))
if (rows.some((row) => !row.ok)) {
  console.error("실패:", rows.filter((row) => !row.ok).map((row) => row.name).join(", "))
  process.exit(1)
}
