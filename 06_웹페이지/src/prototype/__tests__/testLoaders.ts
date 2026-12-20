import { CHAR_SIZE } from "../characters"
import { setLoadersForTest } from "../characterLoad"
import type { Raster } from "../raster"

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

export function knightLike(): Raster {
  const r: Raster = { width: S, height: S, data: new Uint8ClampedArray(S * S * 4) }
  fillRect(r, 150, 150, 420, 420, hsl2rgb(265, 0.45, 0.7))
  fillRect(r, 440, 60, 580, 140, hsl2rgb(22, 0.85, 0.9))
  fillRect(r, 479, 91, 492, 104, hsl2rgb(40, 0.8, 0.55))
  fillRect(r, 520, 100, 534, 112, hsl2rgb(40, 0.8, 0.55))
  fillRect(r, 760, 380, 940, 600, hsl2rgb(185, 0.5, 0.35))
  return r
}

function effectLike(index: number): Raster {
  const r: Raster = { width: S, height: S, data: new Uint8ClampedArray(S * S * 4) }
  if (index === 3) return r
  const tone = 40 + index * 50
  for (let p = 0; p < S * S; p += 1) {
    r.data[p * 4] = tone
    r.data[p * 4 + 1] = 180
    r.data[p * 4 + 2] = 220
    r.data[p * 4 + 3] = 160
  }
  return r
}

export function installTestLoaders(): void {
  setLoadersForTest({
    character: async () => knightLike(),
    effect: async (index) => effectLike(index),
  })
}
