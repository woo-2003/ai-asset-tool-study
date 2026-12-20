import { type Raster, WORK_SIZE } from "./raster"

const cache = new WeakMap<Uint8ClampedArray, HTMLCanvasElement>()

export function rasterCanvas(raster: Raster): HTMLCanvasElement {
  const found = cache.get(raster.data)
  if (found) return found
  const canvas = document.createElement("canvas")
  canvas.width = raster.width
  canvas.height = raster.height
  const context = canvas.getContext("2d")
  if (context) {
    context.putImageData(new ImageData(new Uint8ClampedArray(raster.data), raster.width, raster.height), 0, 0)
  }
  cache.set(raster.data, canvas)
  return canvas
}

export function renderBoard(raster: Raster, x: number, y: number, scale: number): HTMLCanvasElement {
  const canvas = document.createElement("canvas")
  canvas.width = WORK_SIZE
  canvas.height = WORK_SIZE
  const context = canvas.getContext("2d")
  if (!context) return canvas
  context.clearRect(0, 0, WORK_SIZE, WORK_SIZE)
  context.drawImage(rasterCanvas(raster), x, y, raster.width * scale, raster.height * scale)
  return canvas
}

/** 브라우저 지역 시각. 예: asset_20261201_022946.png */
export function assetFileName(date: Date): string {
  const pad = (value: number) => String(value).padStart(2, "0")
  const stamp = `${date.getFullYear()}${pad(date.getMonth() + 1)}${pad(date.getDate())}_${pad(date.getHours())}${pad(date.getMinutes())}${pad(date.getSeconds())}`
  return `asset_${stamp}.png`
}

export function downloadBoard(raster: Raster): void {
  const canvas = document.createElement("canvas")
  canvas.width = WORK_SIZE
  canvas.height = WORK_SIZE
  const context = canvas.getContext("2d")
  if (context) {
    context.clearRect(0, 0, WORK_SIZE, WORK_SIZE)
    context.drawImage(rasterCanvas(raster), 0, 0, WORK_SIZE, WORK_SIZE)
  }
  const link = document.createElement("a")
  link.href = canvas.toDataURL("image/png")
  link.download = assetFileName(new Date())
  link.click()
}
