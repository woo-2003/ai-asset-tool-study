// 부분 재생성 시제품의 캐릭터 원화와 부위별 모의 생성 로직 (DOM 없음, 테스트 가능)
//
// 원화 3장(기사, 마법사, 궁수)은 AI 이미지 생성 모델로 미리 만들어 둔 그림이다.
// 이 파일은 실제 생성 모델을 부르지 않는다. 칠한 곳 안에서만 고른 부위의 색과 빛을 바꾸거나
// 배경 효과를 바꿔, 부분 재생성이 어떻게 보일지 흉내 낸다(오즈의 마법사 방식).
// 규칙: 칠한 곳 밖의 픽셀은 절대 바뀌지 않는다(featherWeights는 칠한 곳 안쪽으로만 번진다).

import type { Raster } from "./raster"

export const CHAR_SIZE = 1024

export const CHAR_IDS = ["knight", "mage", "ranger"] as const
export type CharId = (typeof CHAR_IDS)[number]

export type BodyPartId = "hair" | "eyes" | "outfit" | "weapon"
export type PartId = BodyPartId | "effect"
export const BODY_PARTS: BodyPartId[] = ["hair", "eyes", "outfit", "weapon"]

type Range = [number, number]
type Rule = { hue: Range; sat: number; light: Range }
/** [이름, 바꿀 색상(도), 채도 배율, 밝기 배율]. 첫 보기는 원래 색이다. */
type Option = [string, number?, number?, number?]
type Box = [number, number, number, number]
/** [x1, y1, x2, y2, 반지름]: 선분에서 반지름 안쪽 */
type Band = [number, number, number, number, number]

export type PartDef = {
  label: string
  rules: Rule[]
  center?: number
  boxes?: Box[]
  exclude?: Box[]
  ell?: Array<[number, number, number, number]>
  band?: Band
  notBand?: Band
  options: Option[]
}

export type CharDef = {
  label: string
  /** 처음 배경 효과 번호 (EFFECT_NAMES) */
  effect: number
  parts: Record<BodyPartId, PartDef>
}

export const EFFECT_NAMES = ["금빛 입자", "푸른 마법진", "꽃잎", "효과 없음"] as const
export const NO_EFFECT = 3

const one = (hue: Range, sat: number, light: Range): Rule[] => [{ hue, sat, light }]

export const CHARS: Record<CharId, CharDef> = {
  knight: {
    label: "기사",
    effect: 1,
    parts: {
      hair: {
        label: "머리 색",
        rules: one([242, 292], 0.1, [0.22, 0.98]),
        options: [["라벤더"], ["은빛", 225, 0.3, 1.03], ["벚꽃 분홍", 335, 1.25], ["금발", 45, 1.5, 0.98], ["흑청", 228, 1, 0.55]],
      },
      eyes: {
        label: "눈 색",
        rules: [
          { hue: [28, 62], sat: 0.25, light: [0.3, 0.86] },
          { hue: [4, 28], sat: 0.25, light: [0.28, 0.72] },
        ],
        center: 35,
        ell: [
          [485, 97, 10, 8],
          [527, 106, 9, 7],
        ],
        options: [["호박색"], ["청록", 175], ["진홍", 352], ["보라", 275]],
      },
      outfit: {
        label: "옷 색",
        rules: one([168, 206], 0.12, [0.12, 0.62]),
        notBand: [345, 440, 20, 912, 34],
        options: [["청록"], ["진홍", 352, 1.3], ["왕청", 222, 1.3], ["자주", 285, 1.1], ["에메랄드", 150, 1.1]],
      },
      weapon: {
        label: "무기 빛",
        rules: one([148, 202], 0.15, [0.35, 1]),
        band: [345, 440, 20, 912, 34],
        options: [["청록 빛"], ["불꽃", 12, 1.3], ["얼음", 200, 1.1], ["자수정", 280, 1.1], ["황금", 46, 1.2]],
      },
    },
  },
  mage: {
    label: "마법사",
    effect: 0,
    parts: {
      hair: {
        label: "머리 색",
        rules: one([68, 172], 0.1, [0.18, 0.96]),
        boxes: [[360, 0, 660, 200]],
        options: [["민트"], ["은빛", 220, 0.25, 1.05], ["적갈색", 18, 1.2, 0.8], ["금발", 46, 1.4], ["흑발", 230, 0.4, 0.45]],
      },
      eyes: {
        label: "눈 색",
        rules: one([220, 320], 0.08, [0.15, 0.9]),
        ell: [
          [462, 124, 9, 8],
          [504, 113, 9, 8],
        ],
        options: [["보라"], ["호박색", 38, 1.4], ["청록", 178], ["진홍", 352]],
      },
      outfit: {
        label: "옷 색",
        rules: one([212, 252], 0.12, [0.06, 0.52]),
        options: [["남색"], ["자주", 290], ["진녹", 150], ["진홍", 350], ["먹색", 230, 0.2, 0.7]],
      },
      weapon: {
        label: "수정 빛",
        rules: one([8, 62], 0.5, [0.4, 1]),
        boxes: [
          [170, 0, 350, 320],
          [620, 80, 790, 270],
        ],
        options: [["주황 불꽃"], ["얼음 결정", 195], ["자수정", 280], ["에메랄드", 140]],
      },
    },
  },
  ranger: {
    label: "궁수",
    effect: 2,
    parts: {
      hair: {
        label: "머리 색",
        rules: one([192, 238], 0.15, [0.22, 0.96]),
        boxes: [[380, 0, 640, 196]],
        options: [["하늘색"], ["은빛", 220, 0.25, 1.05], ["분홍", 335, 1.1], ["주황", 24, 1.3], ["흑발", 225, 0.5, 0.45]],
      },
      eyes: {
        label: "눈 색",
        rules: one([300, 365], 0.15, [0.22, 0.86]),
        ell: [
          [480, 112, 11, 11],
          [528, 119, 10, 10],
        ],
        options: [["장밋빛"], ["청록", 178], ["호박색", 38, 1.3], ["보라", 272]],
      },
      outfit: {
        label: "옷 색",
        rules: one([58, 142], 0.08, [0.1, 0.72]),
        boxes: [[300, 150, 720, 640]],
        options: [["숲색"], ["남색", 222, 1.2], ["와인", 345, 1.2], ["회색", 0, 0.1]],
      },
      weapon: {
        label: "활",
        rules: one([8, 64], 0.08, [0.06, 0.9]),
        boxes: [[600, 10, 870, 820]],
        exclude: [[630, 350, 770, 440]],
        options: [["갈색 나무"], ["흑단", 20, 0.4, 0.5], ["은백", 210, 0.15, 1.45], ["진홍 칠", 355, 1.6]],
      },
    },
  },
}

export type Recipe = Record<PartId, number>

export function baseRecipe(charId: CharId): Recipe {
  return { hair: 0, eyes: 0, outfit: 0, weapon: 0, effect: CHARS[charId].effect }
}

export function partLabel(charId: CharId, part: PartId): string {
  return part === "effect" ? "배경 효과" : CHARS[charId].parts[part].label
}

export function optionNames(charId: CharId, part: PartId): string[] {
  return part === "effect" ? [...EFFECT_NAMES] : CHARS[charId].parts[part].options.map((o) => o[0])
}

// ---------- 색 계산 ----------

export type Hsl = { H: Float32Array; S: Float32Array; L: Float32Array }

export function computeHsl(image: Raster): Hsl {
  const n = image.width * image.height
  const H = new Float32Array(n)
  const S = new Float32Array(n)
  const L = new Float32Array(n)
  const d = image.data
  for (let p = 0; p < n; p += 1) {
    const r = d[p * 4] / 255
    const g = d[p * 4 + 1] / 255
    const b = d[p * 4 + 2] / 255
    const mx = Math.max(r, g, b)
    const mn = Math.min(r, g, b)
    const l = (mx + mn) / 2
    let h = 0
    let s = 0
    if (mx !== mn) {
      const dd = mx - mn
      s = l > 0.5 ? dd / (2 - mx - mn) : dd / (mx + mn)
      if (mx === r) h = ((g - b) / dd + (g < b ? 6 : 0)) * 60
      else if (mx === g) h = ((b - r) / dd + 2) * 60
      else h = ((r - g) / dd + 4) * 60
    }
    H[p] = h
    S[p] = s
    L[p] = l
  }
  return { H, S, L }
}

/** 범위 안이면 1, 범위 밖 10도까지는 서서히 0으로. 끝이 360을 넘으면 0도 근처를 이어 본다. */
function hueIn(h: number, [a, b]: Range): number {
  const fade = 10
  const hh = b > 360 && h < b - 360 ? h + 360 : h
  if (hh >= a && hh <= b) return 1
  const dist = hh < a ? a - hh : hh - b
  return dist < fade ? 1 - dist / fade : 0
}

function bandDist(x: number, y: number, [x1, y1, x2, y2]: Band): number {
  const dx = x2 - x1
  const dy = y2 - y1
  const t = Math.max(0, Math.min(1, ((x - x1) * dx + (y - y1) * dy) / (dx * dx + dy * dy)))
  return Math.hypot(x - (x1 + dx * t), y - (y1 + dy * t))
}

function inRegion(x: number, y: number, part: PartDef): boolean {
  if (part.band && bandDist(x, y, part.band) > part.band[4]) return false
  if (part.notBand && bandDist(x, y, part.notBand) <= part.notBand[4]) return false
  if (part.ell && !part.ell.some(([cx, cy, rx, ry]) => ((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2 <= 1)) return false
  if (part.exclude && part.exclude.some(([x0, y0, x1, y1]) => x >= x0 && x <= x1 && y >= y0 && y <= y1)) return false
  if (!part.boxes) return true
  return part.boxes.some(([x0, y0, x1, y1]) => x >= x0 && x <= x1 && y >= y0 && y <= y1)
}

/** 픽셀 p가 부위에 속하는 정도(0~1). 언제나 처음 원화(base)의 색으로 판단한다. */
export function membership(base: Raster, hsl: Hsl, p: number, part: PartDef): number {
  if (base.data[p * 4 + 3] < 51) return 0
  const x = p % base.width
  const y = (p / base.width) | 0
  if (!inRegion(x, y, part)) return 0
  let best = 0
  for (const rule of part.rules) {
    const hm = hueIn(hsl.H[p], rule.hue)
    if (!hm) continue
    const sm = Math.min(1, Math.max(0, (hsl.S[p] - rule.sat) / 0.06 + 1))
    const lm = hsl.L[p] < rule.light[0] || hsl.L[p] > rule.light[1] ? 0 : 1
    best = Math.max(best, hm * sm * lm)
  }
  return best
}

function isBackground(base: Raster, p: number): boolean {
  return base.data[p * 4 + 3] < 128
}

function hslToRgb(h: number, s: number, l: number): [number, number, number] {
  const hh = (((h % 360) + 360) % 360) / 360
  if (s === 0) return [l, l, l]
  const q = l < 0.5 ? l * (1 + s) : l + s - l * s
  const p = 2 * l - q
  const f = (t0: number) => {
    let t = t0
    if (t < 0) t += 1
    if (t > 1) t -= 1
    if (t < 1 / 6) return p + (q - p) * 6 * t
    if (t < 1 / 2) return q
    if (t < 2 / 3) return p + (q - p) * (2 / 3 - t) * 6
    return p
  }
  return [f(hh + 1 / 3), f(hh), f(hh - 1 / 3)]
}

// ---------- 칠한 곳 판단 ----------

export function partSizes(charId: CharId, base: Raster, hsl: Hsl): Record<PartId, number> {
  const parts = CHARS[charId].parts
  const sizes: Record<PartId, number> = { hair: 0, eyes: 0, outfit: 0, weapon: 0, effect: 0 }
  const n = base.width * base.height
  for (let p = 0; p < n; p += 1) {
    if (isBackground(base, p)) {
      sizes.effect += 1
      continue
    }
    for (const id of BODY_PARTS) if (membership(base, hsl, p, parts[id]) > 0.5) sizes[id] += 1
  }
  return sizes
}

/**
 * 칠한 곳이 어느 부위인지 가능성이 높은 순서로 돌려준다.
 * 점수 = 그 부위를 덮은 비율 x 칠한 곳 가운데 그 부위의 몫의 제곱근.
 * 눈처럼 작은 부위도 큰 붓으로 칠했을 때 잡히고, 머리를 칠하다 눈을 스친 경우는 머리가 앞선다.
 * 첫 번째가 기본값이고, 사람이 화면에서 다른 부위로 바꿀 수 있다.
 */
export function rankParts(
  charId: CharId,
  base: Raster,
  hsl: Hsl,
  sizes: Record<PartId, number>,
  mask: ArrayLike<number>,
): PartId[] {
  const parts = CHARS[charId].parts
  const hit: Record<PartId, number> = { hair: 0, eyes: 0, outfit: 0, weapon: 0, effect: 0 }
  let total = 0
  for (let p = 0; p < mask.length; p += 1) {
    if (!mask[p]) continue
    total += 1
    if (isBackground(base, p)) {
      hit.effect += 1
      continue
    }
    for (const id of BODY_PARTS) if (membership(base, hsl, p, parts[id]) > 0.5) hit[id] += 1
  }
  if (!total) return []
  const ids: PartId[] = [...BODY_PARTS, "effect"]
  return ids
    .filter((id) => sizes[id] > 0 && hit[id] >= Math.min(60, sizes[id] * 0.25))
    .map((id) => ({ id, score: (hit[id] / sizes[id]) * Math.sqrt(hit[id] / total) }))
    .sort((a, b) => b.score - a.score)
    .map((r) => r.id)
}

/** 부위 전체 자리(3픽셀 넓힘). 0 또는 255. 사람이 버튼을 눌렀을 때만 마스크에 더한다. */
export function partArea(charId: CharId, part: PartId, base: Raster, hsl: Hsl): Uint8ClampedArray {
  const size = base.width
  const n = size * base.height
  const core = new Uint8Array(n)
  for (let p = 0; p < n; p += 1) {
    if (part === "effect") core[p] = isBackground(base, p) ? 1 : 0
    else core[p] = membership(base, hsl, p, CHARS[charId].parts[part]) > 0.3 ? 1 : 0
  }
  const area = new Uint8ClampedArray(n)
  const r = 3
  for (let y = 0; y < base.height; y += 1)
    for (let x = 0; x < size; x += 1) {
      if (!core[y * size + x]) continue
      for (let dy = -r; dy <= r; dy += 1)
        for (let dx = -r; dx <= r; dx += 1) {
          const xx = x + dx
          const yy = y + dy
          if (xx >= 0 && yy >= 0 && xx < size && yy < base.height) area[yy * size + xx] = 255
        }
    }
  return area
}

/** 칠한 곳 안쪽으로만 부드럽게 줄어드는 가중치. 칠하지 않은 픽셀은 언제나 0이다. */
export function featherWeights(mask: ArrayLike<number>, size: number): Float32Array {
  const r = 5
  const w = new Float32Array(size * size)
  const tmp = new Float32Array(size * size)
  const on = (i: number) => (mask[i] ? 1 : 0)
  for (let y = 0; y < size; y += 1) {
    let acc = 0
    for (let x = -r; x <= r; x += 1) acc += x >= 0 && x < size ? on(y * size + x) : 0
    for (let x = 0; x < size; x += 1) {
      tmp[y * size + x] = acc / (2 * r + 1)
      const out = x - r
      const inn = x + r + 1
      if (out >= 0) acc -= on(y * size + out)
      if (inn < size) acc += on(y * size + inn)
    }
  }
  for (let x = 0; x < size; x += 1) {
    let acc = 0
    for (let y = -r; y <= r; y += 1) acc += y >= 0 && y < size ? tmp[y * size + x] : 0
    for (let y = 0; y < size; y += 1) {
      const i = y * size + x
      w[i] = mask[i] ? Math.min(1, (acc / (2 * r + 1)) * 1.6) : 0
      const out = y - r
      const inn = y + r + 1
      if (out >= 0) acc -= tmp[out * size + x]
      if (inn < size) acc += tmp[inn * size + x]
    }
  }
  return w
}

// ---------- 결과 만들기 ----------

function cloneOf(r: Raster): Raster {
  return { width: r.width, height: r.height, data: new Uint8ClampedArray(r.data) }
}

/**
 * current 그림에서 부위의 색을 option으로 바꾼 새 그림.
 * 색은 언제나 처음 원화(base, hsl) 기준으로 계산하므로 여러 번 바꿔도 색이 탁해지지 않는다.
 * weights가 있으면 그 값만큼만 섞는다(칠한 곳 밖은 0이므로 그대로).
 */
export function recolor(
  charId: CharId,
  part: BodyPartId,
  option: number,
  base: Raster,
  hsl: Hsl,
  current: Raster,
  weights: Float32Array | null,
): Raster {
  const def = CHARS[charId].parts[part]
  const out = cloneOf(current)
  const src = current.data
  const opt = def.options[option]
  const range = def.rules[0].hue
  const center = def.center ?? (range[0] + range[1]) / 2
  const th = opt[1] ?? 0
  const sMul = opt[2] ?? 1
  const lMul = opt[3] ?? 1
  const n = base.width * base.height
  for (let p = 0; p < n; p += 1) {
    const w = weights ? weights[p] : 1
    if (!w) continue
    const m = membership(base, hsl, p, def)
    if (!m) continue
    // 부위에 걸친 정도(m)만큼 새 색, 나머지는 처음 원화. 그것을 붓 가중치(w)만큼 지금 그림에 섞는다.
    let r = base.data[p * 4]
    let g = base.data[p * 4 + 1]
    let b = base.data[p * 4 + 2]
    if (option !== 0) {
      const [nr, ng, nb] = hslToRgb(th + (hsl.H[p] - center) * 0.6, Math.min(1, hsl.S[p] * sMul), Math.min(1, hsl.L[p] * lMul))
      r = r * (1 - m) + nr * 255 * m
      g = g * (1 - m) + ng * 255 * m
      b = b * (1 - m) + nb * 255 * m
    }
    out.data[p * 4] = src[p * 4] * (1 - w) + r * w
    out.data[p * 4 + 1] = src[p * 4 + 1] * (1 - w) + g * w
    out.data[p * 4 + 2] = src[p * 4 + 2] * (1 - w) + b * w
  }
  return out
}

/** from에서 weights만큼 to를 섞은 새 그림(배경 효과 바꾸기에 쓴다). */
export function blendRaster(from: Raster, to: Raster, weights: Float32Array): Raster {
  const out = cloneOf(from)
  for (let p = 0; p < weights.length; p += 1) {
    const k = weights[p]
    if (!k) continue
    for (let c = 0; c < 4; c += 1) out.data[p * 4 + c] = from.data[p * 4 + c] * (1 - k) + to.data[p * 4 + c] * k
  }
  return out
}

/** bg 위에 fg를 얹은 그림(source-over). */
export function compositeRaster(bg: Raster, fg: Raster): Raster {
  const out = { width: fg.width, height: fg.height, data: new Uint8ClampedArray(fg.data.length) }
  const o = out.data
  for (let i = 0; i < o.length; i += 4) {
    const fa = fg.data[i + 3] / 255
    const ba = bg.data[i + 3] / 255
    const a = fa + ba * (1 - fa)
    if (a <= 0) continue
    for (let c = 0; c < 3; c += 1) o[i + c] = (fg.data[i + c] * fa + bg.data[i + c] * ba * (1 - fa)) / a
    o[i + 3] = Math.round(a * 255)
  }
  return out
}

/** 지금 보기를 빼고 최대 count개를 고른다. */
export function pickRegionOptions(total: number, current: number, count: number, rng: () => number): number[] {
  const pool = Array.from({ length: total }, (_, i) => i).filter((i) => i !== current)
  for (let i = pool.length - 1; i > 0; i -= 1) {
    const j = Math.floor(rng() * (i + 1))
    ;[pool[i], pool[j]] = [pool[j], pool[i]]
  }
  return pool.slice(0, count)
}

/** 전체 다시 만들기 한 개: 처음 원화에서 모든 부위와 배경 효과를 무작위로 다시 고른다. */
export function makeFullVariant(
  charId: CharId,
  base: Raster,
  hsl: Hsl,
  rng: () => number,
): { fg: Raster; recipe: Recipe; changed: string[] } {
  const recipe = baseRecipe(charId)
  recipe.effect = Math.floor(rng() * EFFECT_NAMES.length)
  let fg = cloneOf(base)
  const changed: string[] = []
  for (const id of BODY_PARTS) {
    const def = CHARS[charId].parts[id]
    const pick = Math.floor(rng() * def.options.length)
    recipe[id] = pick
    if (pick) {
      fg = recolor(charId, id, pick, base, hsl, fg, null)
      changed.push(def.options[pick][0])
    }
  }
  return { fg, recipe, changed }
}

/** 부분 결과의 작은 그림에 쓸 정사각형 [x, y, 한 변]. 칠한 곳 둘레를 보여 준다. */
export function maskCrop(mask: ArrayLike<number>, size: number): [number, number, number] | null {
  let x0 = size
  let y0 = size
  let x1 = -1
  let y1 = -1
  for (let p = 0; p < mask.length; p += 1) {
    if (!mask[p]) continue
    const x = p % size
    const y = (p / size) | 0
    if (x < x0) x0 = x
    if (x > x1) x1 = x
    if (y < y0) y0 = y
    if (y > y1) y1 = y
  }
  if (x1 < 0) return null
  const side = Math.min(size, Math.max(260, x1 - x0 + 80, y1 - y0 + 80))
  const cx = (x0 + x1) / 2
  const cy = (y0 + y1) / 2
  const x = Math.round(Math.min(size - side, Math.max(0, cx - side / 2)))
  const y = Math.round(Math.min(size - side, Math.max(0, cy - side / 2)))
  return [x, y, side]
}

// ---------- 배경 효과 (직접 그린 SVG, 512 좌표로 그려 1024로 키움) ----------

export function effectSvg(index: number): string | null {
  if (index === NO_EFFECT) return null
  const defs = `<filter id="eG2" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="2.2"/></filter>
    <radialGradient id="eR" cx="50%" cy="46%" r="50%"><stop offset="0" stop-color="#fff3c8" stop-opacity=".95"/><stop offset=".55" stop-color="#ffd476" stop-opacity=".35"/><stop offset="1" stop-color="#ffcc5a" stop-opacity="0"/></radialGradient>
    <radialGradient id="eB" cx="50%" cy="50%" r="50%"><stop offset="0" stop-color="#bfefff" stop-opacity=".7"/><stop offset="1" stop-color="#3fa9ff" stop-opacity="0"/></radialGradient>
    <radialGradient id="eP" cx="50%" cy="46%" r="50%"><stop offset="0" stop-color="#fff0f6" stop-opacity=".9"/><stop offset="1" stop-color="#ffb3cf" stop-opacity="0"/></radialGradient>`
  const star = (x: number, y: number, s: number, c: string) =>
    `<path d="M${x} ${y - s * 2.6} L ${x + s * 0.55} ${y - s * 0.55} L ${x + s * 2.6} ${y} L ${x + s * 0.55} ${y + s * 0.55} L ${x} ${y + s * 2.6} L ${x - s * 0.55} ${y + s * 0.55} L ${x - s * 2.6} ${y} L ${x - s * 0.55} ${y - s * 0.55} Z" fill="${c}"/>`
  let inner = ""
  if (index === 0) {
    const dots = [
      [60, 120, 3], [96, 260, 2], [80, 400, 3], [140, 470, 2], [420, 90, 3], [460, 220, 2],
      [440, 360, 3], [380, 470, 2], [200, 40, 2], [300, 30, 3], [30, 330, 2], [490, 300, 2],
    ]
      .map(([x, y, r]) => `<circle cx="${x}" cy="${y}" r="${r * 2.2}" fill="#ffd476" opacity=".35" filter="url(#eG2)"/><circle cx="${x}" cy="${y}" r="${r}" fill="#fff6d6"/>`)
      .join("")
    inner = `<circle cx="256" cy="236" r="240" fill="url(#eR)"/>
      <path d="M20 380 Q 150 300 256 340 T 500 300" fill="none" stroke="#ffd27a" stroke-width="6" stroke-linecap="round" opacity=".45" filter="url(#eG2)"/>
      <path d="M30 140 Q 160 200 260 150 T 490 170" fill="none" stroke="#ffe7a8" stroke-width="4" stroke-linecap="round" opacity=".4" filter="url(#eG2)"/>
      ${dots}${star(70, 200, 5, "#fff6d6")}${star(452, 130, 6, "#fff6d6")}${star(470, 410, 4, "#fff6d6")}${star(110, 440, 4, "#fff6d6")}`
  } else if (index === 1) {
    const ticks = Array.from({ length: 36 }, (_, i) => {
      const a = (i * Math.PI) / 18
      const r2 = i % 3 ? 214 : 222
      return `<path d="M${256 + Math.cos(a) * 206} ${256 + Math.sin(a) * 206} L ${256 + Math.cos(a) * r2} ${256 + Math.sin(a) * r2}" stroke="#8fe2ff" stroke-width="2"/>`
    }).join("")
    inner = `<circle cx="256" cy="256" r="240" fill="url(#eB)"/>
      <g opacity=".75">
        <circle cx="256" cy="256" r="222" fill="none" stroke="#5fd0ff" stroke-width="3"/>
        <circle cx="256" cy="256" r="196" fill="none" stroke="#b8ecff" stroke-width="1.6" stroke-dasharray="10 8"/>
        <polygon points="256,62 424,353 88,353" fill="none" stroke="#7fdcff" stroke-width="2"/>
        <polygon points="256,450 88,159 424,159" fill="none" stroke="#7fdcff" stroke-width="2"/>
        ${ticks}
      </g>
      ${star(60, 110, 5, "#d8f6ff")}${star(456, 96, 6, "#d8f6ff")}${star(470, 420, 5, "#d8f6ff")}${star(48, 400, 4, "#d8f6ff")}`
  } else {
    const petal = (x: number, y: number, a: number, s: number, c: string) =>
      `<path transform="translate(${x} ${y}) rotate(${a}) scale(${s})" d="M0 -12 Q 9 -6 6 6 Q 3 11 0 8 Q -3 11 -6 6 Q -9 -6 0 -12 Z" fill="${c}" opacity=".95"/>`
    const petals = [
      [60, 90, 20, 1.5], [110, 250, -40, 1.2], [440, 150, 60, 1.6], [470, 300, 10, 1.1], [60, 380, -20, 1.4], [430, 450, 40, 1.2],
      [210, 40, 80, 1.0], [330, 60, -30, 1.1], [150, 470, 30, 1.3], [500, 60, 50, 1.0], [30, 230, 70, 1.1], [380, 400, -60, 1.0],
    ]
      .map(([x, y, a, s], i) => petal(x, y, a, s, i % 2 ? "#ffc9dc" : "#ffdde9"))
      .join("")
    inner = `<circle cx="256" cy="236" r="240" fill="url(#eP)"/>${petals}
      <path d="M20 420 Q 160 340 300 390 T 510 350" fill="none" stroke="#ffc2d8" stroke-width="5" stroke-linecap="round" opacity=".4" filter="url(#eG2)"/>`
  }
  return `<svg xmlns="http://www.w3.org/2000/svg" width="1024" height="1024" viewBox="0 0 512 512"><defs>${defs}</defs>${inner}</svg>`
}
