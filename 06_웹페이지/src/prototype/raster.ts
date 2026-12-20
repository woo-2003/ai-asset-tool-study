export type Raster = {
  width: number
  height: number
  data: Uint8ClampedArray
}

export const WORK_SIZE = 1024

export function createRaster(width: number, height: number): Raster {
  return { width, height, data: new Uint8ClampedArray(width * height * 4) }
}

export function cloneRaster(source: Raster): Raster {
  return {
    width: source.width,
    height: source.height,
    data: new Uint8ClampedArray(source.data),
  }
}

export function mulberry32(seed: number): () => number {
  let state = seed >>> 0
  return () => {
    state = (state + 0x6d2b79f5) >>> 0
    let value = state
    value = Math.imul(value ^ (value >>> 15), value | 1)
    value ^= value + Math.imul(value ^ (value >>> 7), value | 61)
    return ((value ^ (value >>> 14)) >>> 0) / 4294967296
  }
}

export function blendPixel(
  data: Uint8ClampedArray,
  width: number,
  height: number,
  x: number,
  y: number,
  red: number,
  green: number,
  blue: number,
  alpha: number,
): void {
  if (x < 0 || y < 0 || x >= width || y >= height || alpha <= 0) return
  const index = (y * width + x) * 4
  const src = alpha / 255
  const dst = data[index + 3] / 255
  const out = src + dst * (1 - src)
  if (out <= 0) return
  data[index] = (red * src + data[index] * dst * (1 - src)) / out
  data[index + 1] = (green * src + data[index + 1] * dst * (1 - src)) / out
  data[index + 2] = (blue * src + data[index + 2] * dst * (1 - src)) / out
  data[index + 3] = Math.round(out * 255)
}

export function fillEllipse(
  raster: Raster,
  cx: number,
  cy: number,
  rx: number,
  ry: number,
  color: [number, number, number, number],
): void {
  const x0 = Math.max(0, Math.floor(cx - rx))
  const x1 = Math.min(raster.width - 1, Math.ceil(cx + rx))
  const y0 = Math.max(0, Math.floor(cy - ry))
  const y1 = Math.min(raster.height - 1, Math.ceil(cy + ry))
  for (let y = y0; y <= y1; y += 1) {
    for (let x = x0; x <= x1; x += 1) {
      const nx = (x + 0.5 - cx) / rx
      const ny = (y + 0.5 - cy) / ry
      if (nx * nx + ny * ny <= 1) {
        blendPixel(raster.data, raster.width, raster.height, x, y, color[0], color[1], color[2], color[3])
      }
    }
  }
}
