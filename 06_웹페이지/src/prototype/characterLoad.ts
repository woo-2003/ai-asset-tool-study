import { CHAR_SIZE, effectSvg, type CharId } from "./characters"
import type { Raster } from "./raster"

type Loaders = {
  character: (id: CharId) => Promise<Raster>
  effect: (index: number) => Promise<Raster>
}

const characterCache = new Map<CharId, Promise<Raster>>()
const effectCache = new Map<number, Promise<Raster>>()

function emptyRaster(): Raster {
  return { width: CHAR_SIZE, height: CHAR_SIZE, data: new Uint8ClampedArray(CHAR_SIZE * CHAR_SIZE * 4) }
}

async function rasterFromUrl(url: string): Promise<Raster> {
  const image = new Image()
  image.src = url
  await image.decode()
  const canvas = document.createElement("canvas")
  canvas.width = CHAR_SIZE
  canvas.height = CHAR_SIZE
  const context = canvas.getContext("2d")
  if (!context) throw new Error("그림을 그릴 수 없습니다.")
  context.clearRect(0, 0, CHAR_SIZE, CHAR_SIZE)
  context.drawImage(image, 0, 0, CHAR_SIZE, CHAR_SIZE)
  const pixels = context.getImageData(0, 0, CHAR_SIZE, CHAR_SIZE)
  return { width: CHAR_SIZE, height: CHAR_SIZE, data: new Uint8ClampedArray(pixels.data) }
}

async function loadCharacterImage(id: CharId): Promise<Raster> {
  return rasterFromUrl(`${import.meta.env.BASE_URL}prototype/${id}.webp`)
}

async function loadEffectImage(index: number): Promise<Raster> {
  const svg = effectSvg(index)
  if (!svg) return emptyRaster()
  return rasterFromUrl(`data:image/svg+xml;charset=utf-8,${encodeURIComponent(svg)}`)
}

let loaders: Loaders = {
  character: loadCharacterImage,
  effect: loadEffectImage,
}

export function setLoadersForTest(next: Partial<Loaders>): void {
  loaders = { ...loaders, ...next }
  characterCache.clear()
  effectCache.clear()
}

export function loadCharacter(id: CharId): Promise<Raster> {
  const cached = characterCache.get(id)
  if (cached) return cached
  const pending = loaders.character(id)
  characterCache.set(id, pending)
  return pending
}

export function loadEffect(index: number): Promise<Raster> {
  const cached = effectCache.get(index)
  if (cached) return cached
  const pending = loaders.effect(index)
  effectCache.set(index, pending)
  return pending
}
