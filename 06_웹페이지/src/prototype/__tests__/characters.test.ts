import { describe, expect, it } from "vitest"
import {
  CHAR_SIZE,
  CHARS,
  baseRecipe,
  blendRaster,
  compositeRaster,
  computeHsl,
  effectSvg,
  featherWeights,
  makeFullVariant,
  maskCrop,
  membership,
  partArea,
  partSizes,
  pickRegionOptions,
  rankParts,
  recolor,
} from "../characters"
import type { Raster } from "../raster"

// 실제 원화(webp)는 테스트 환경에서 읽기 어렵다. 그래서 기사 원화의 좌표와 색 신호에 맞춘 합성 그림을 쓴다.
// 라벤더 머리(색상 265도), 호박색 눈, 청록 옷, 나머지는 투명(배경).
const S = CHAR_SIZE
function hsl2rgb(h: number, s: number, l: number): [number, number, number] {
  const k = (n: number) => (n + h / 30) % 12
  const a = s * Math.min(l, 1 - l)
  const f = (n: number) => l - a * Math.max(-1, Math.min(k(n) - 3, Math.min(9 - k(n), 1)))
  return [Math.round(f(0) * 255), Math.round(f(8) * 255), Math.round(f(4) * 255)]
}
function fillRect(r: Raster, x0: number, y0: number, x1: number, y1: number, rgb: [number, number, number]) {
  for (let y = y0; y < y1; y += 1)
    for (let x = x0; x < x1; x += 1) {
      const i = (y * S + x) * 4
      r.data[i] = rgb[0]
      r.data[i + 1] = rgb[1]
      r.data[i + 2] = rgb[2]
      r.data[i + 3] = 255
    }
}
function knightLike(): Raster {
  const r: Raster = { width: S, height: S, data: new Uint8ClampedArray(S * S * 4) }
  fillRect(r, 150, 150, 420, 420, hsl2rgb(265, 0.45, 0.7)) // 머리
  fillRect(r, 440, 60, 580, 140, hsl2rgb(22, 0.85, 0.9)) // 얼굴 피부
  fillRect(r, 479, 91, 492, 104, hsl2rgb(40, 0.8, 0.55)) // 왼눈
  fillRect(r, 520, 100, 534, 112, hsl2rgb(40, 0.8, 0.55)) // 오른눈
  fillRect(r, 760, 380, 940, 600, hsl2rgb(185, 0.5, 0.35)) // 옷(망토)
  return r
}
function brush(mask: Uint8ClampedArray, cx: number, cy: number, rad: number) {
  for (let y = cy - rad; y <= cy + rad; y += 1)
    for (let x = cx - rad; x <= cx + rad; x += 1) if ((x - cx) ** 2 + (y - cy) ** 2 <= rad * rad) mask[y * S + x] = 255
}

const base = knightLike()
const hsl = computeHsl(base)
const sizes = partSizes("knight", base, hsl)

describe("부위 알아보기", () => {
  it("머리를 칠하면 머리 색이 첫 후보다", () => {
    const mask = new Uint8ClampedArray(S * S)
    brush(mask, 260, 260, 60)
    expect(rankParts("knight", base, hsl, sizes, mask)[0]).toBe("hair")
  })
  it("두 눈을 기본 붓(반지름 28)으로 그으면 눈 색이 첫 후보다", () => {
    const mask = new Uint8ClampedArray(S * S)
    for (let x = 485; x <= 527; x += 3) brush(mask, x, 100, 28)
    expect(rankParts("knight", base, hsl, sizes, mask)[0]).toBe("eyes")
  })
  it("빈 곳을 칠하면 배경 효과다", () => {
    const mask = new Uint8ClampedArray(S * S)
    brush(mask, 900, 900, 50)
    expect(rankParts("knight", base, hsl, sizes, mask)).toEqual(["effect"])
  })
  it("아무것도 칠하지 않으면 후보가 없다", () => {
    expect(rankParts("knight", base, hsl, sizes, new Uint8ClampedArray(S * S))).toEqual([])
  })
  it("부위 전체 칠하기는 그 부위 픽셀을 모두 덮는다", () => {
    const area = partArea("knight", "outfit", base, hsl)
    const part = CHARS.knight.parts.outfit
    for (let p = 0; p < S * S; p += 37) if (membership(base, hsl, p, part) > 0.3) expect(area[p]).toBe(255)
  })
})

describe("칠한 곳 밖은 바뀌지 않는다", () => {
  const mask = new Uint8ClampedArray(S * S)
  brush(mask, 260, 260, 40)
  const w = featherWeights(mask, S)
  it("가중치는 칠한 곳 밖에서 0이다", () => {
    for (let p = 0; p < S * S; p += 1) if (!mask[p]) expect(w[p]).toBe(0)
  })
  it("색 바꾸기 결과는 칠한 곳 밖 픽셀이 같고, 안쪽은 달라진다", () => {
    const out = recolor("knight", "hair", 3, base, hsl, base, w)
    let inside = 0
    for (let p = 0; p < S * S; p += 1) {
      const same = [0, 1, 2, 3].every((c) => out.data[p * 4 + c] === base.data[p * 4 + c])
      if (!mask[p]) expect(same).toBe(true)
      else if (!same) inside += 1
    }
    expect(inside).toBeGreaterThan(1000)
  })
  it("배경 효과 섞기도 칠한 곳 밖은 그대로다", () => {
    const a: Raster = { width: S, height: S, data: new Uint8ClampedArray(S * S * 4).fill(40) }
    const b: Raster = { width: S, height: S, data: new Uint8ClampedArray(S * S * 4).fill(200) }
    const out = blendRaster(a, b, w)
    for (let p = 0; p < S * S; p += 1) if (!mask[p]) expect(out.data[p * 4]).toBe(40)
  })
})

describe("색 바꾸기", () => {
  it("여러 번 바꿔도 처음 원화 기준이라 한 번 바꾼 것과 같다", () => {
    const once = recolor("knight", "hair", 2, base, hsl, base, null)
    const twice = recolor("knight", "hair", 2, base, hsl, recolor("knight", "hair", 3, base, hsl, base, null), null)
    let max = 0
    for (let i = 0; i < once.data.length; i += 1) max = Math.max(max, Math.abs(once.data[i] - twice.data[i]))
    expect(max).toBeLessThanOrEqual(2)
  })
  it("원래 색 보기(0번)로 바꾸면 처음 원화로 돌아간다", () => {
    const changed = recolor("knight", "hair", 2, base, hsl, base, null)
    const back = recolor("knight", "hair", 0, base, hsl, changed, null)
    let max = 0
    for (let i = 0; i < back.data.length; i += 1) max = Math.max(max, Math.abs(back.data[i] - base.data[i]))
    expect(max).toBeLessThanOrEqual(1)
  })
  it("전체 다시 만들기는 처음 원화에서 모든 부위를 고른다", () => {
    const v = makeFullVariant("knight", base, hsl, () => 0.99)
    expect(v.recipe).toEqual({ hair: 4, eyes: 3, outfit: 4, weapon: 4, effect: 3 })
    expect(v.changed.length).toBe(4)
  })
  it("부분 결과 보기는 지금 보기를 빼고 3개다", () => {
    for (let i = 0; i < 20; i += 1) {
      const picks = pickRegionOptions(5, 2, 3, Math.random)
      expect(picks).toHaveLength(3)
      expect(picks).not.toContain(2)
      expect(new Set(picks).size).toBe(3)
    }
  })
})

describe("그 밖의 도구", () => {
  it("처음 보기는 부위마다 0번, 배경 효과는 캐릭터 기본값이다", () => {
    expect(baseRecipe("mage")).toEqual({ hair: 0, eyes: 0, outfit: 0, weapon: 0, effect: CHARS.mage.effect })
  })
  it("겹치기는 위 그림의 알파를 따른다", () => {
    const out = compositeRaster(
      { width: 1, height: 1, data: new Uint8ClampedArray([0, 0, 255, 255]) },
      { width: 1, height: 1, data: new Uint8ClampedArray([255, 0, 0, 128]) },
    )
    expect(Math.abs(out.data[0] - 128)).toBeLessThanOrEqual(1)
    expect(out.data[3]).toBe(255)
  })
  it("결과 작은 그림 자리는 칠한 곳을 담고 화면 안에 있다", () => {
    const mask = new Uint8ClampedArray(S * S)
    brush(mask, 1000, 20, 10)
    const crop = maskCrop(mask, S)
    expect(crop).not.toBeNull()
    const [x, y, side] = crop as [number, number, number]
    expect(x + side).toBeLessThanOrEqual(S)
    expect(y).toBeGreaterThanOrEqual(0)
    expect(x).toBeLessThanOrEqual(990)
  })
  it("효과 없음은 SVG가 없고, 나머지는 SVG 문자열이다", () => {
    expect(effectSvg(3)).toBeNull()
    for (const i of [0, 1, 2]) expect(effectSvg(i)).toMatch(/^<svg /)
  })
})
