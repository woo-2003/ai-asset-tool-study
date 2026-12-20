import { create } from "zustand"
import {
  baseRecipe,
  blendRaster,
  CHARS,
  compositeRaster,
  computeHsl,
  EFFECT_NAMES,
  featherWeights,
  makeFullVariant,
  maskCrop,
  optionNames,
  partArea,
  partLabel,
  partSizes,
  pickRegionOptions,
  rankParts,
  recolor,
  type CharId,
  type Hsl,
  type PartId,
  type Recipe,
} from "./characters"
import { loadCharacter, loadEffect } from "./characterLoad"
import {
  buildEvent,
  createIdentity,
  newSessionId,
  type EventFields,
  type PrototypeEvent,
} from "./events"
import { createHistory, type History } from "./history"
import { cloneRaster, mulberry32, type Raster, WORK_SIZE } from "./raster"
import { parseSession, SESSION_KEY, writeSession, type WaitPreset } from "./session"

export const BRUSH_MIN = 16
export const BRUSH_MAX = 160
export const BRUSH_DEFAULT = 56

export type Tool = "brush" | "eraser" | "move"
export type Mode = "A" | "B"

export type Variant = {
  fg: Raster
  bg: Raster
  recipe: Recipe
  image: Raster
  label: string
  sub: string
}

type Snapshot = {
  fg: Raster
  bg: Raster
  recipe: Recipe
  x: number
  y: number
  scale: number
  mask: Uint8ClampedArray
}

type TransformPayload = {
  kind: "move" | "scale"
  dx: number
  dy: number
  scale: number
}

type PrototypeState = {
  booted: boolean
  mode: Mode
  sessionId: string
  userId: string
  teamId: string
  assetId: CharId | null
  tool: Tool
  brushSize: number
  base: Raster | null
  baseHsl: Hsl | null
  sizes: Record<PartId, number> | null
  fg: Raster | null
  bg: Raster | null
  recipe: Recipe | null
  candidates: PartId[]
  part: PartId | null
  variantPart: PartId | null
  image: Raster | null
  x: number
  y: number
  scale: number
  mask: Uint8ClampedArray
  variants: Variant[]
  variantSource: "full" | "region" | null
  variantCrop: [number, number, number] | null
  selectedVariant: number | null
  busy: boolean
  failSimulate: boolean
  waitPreset: WaitPreset
  hasMask: boolean
  historyTick: number
  generationId: number
  previewIndex: number | null
  generateKind: "full" | "region" | null
  generateFailed: boolean
  freshVariants: boolean
  status: string
  events: PrototypeEvent[]
  history: History<Snapshot> | null
  cursorX: number
  cursorY: number
  stroking: boolean
  lastDab: { x: number; y: number } | null
  paintTick: number
  boot: () => void
  whenReady: () => Promise<void>
  setMode: (mode: Mode) => void
  setTool: (tool: Tool) => void
  setBrushSize: (size: number) => void
  setFailSimulate: (on: boolean) => void
  selectAsset: (id: CharId) => Promise<void>
  setPart: (id: PartId) => void
  fillPart: () => void
  clearMask: () => void
  generateFull: (options?: { delayMs?: number }) => Promise<void>
  cancelGenerate: () => void
  setWaitPreset: (preset: WaitPreset) => void
  setPreviewIndex: (index: number | null) => void
  saveSession: () => void
  selectVariant: (index: number) => void
  beginStroke: () => void
  dab: (boardX: number, boardY: number) => void
  endStroke: () => void
  generateRegion: (options?: { delayMs?: number }) => Promise<void>
  nudge: (dx: number, dy: number) => void
  scaleBy: (factor: number) => void
  setGeometry: (x: number, y: number, scale: number) => void
  commitTransform: (payload: TransformPayload) => void
  undo: () => void
  redo: () => void
  markExported: () => void
  clearLog: () => void
  moveCursor: (dx: number, dy: number) => void
}

const emptyMask = () => new Uint8ClampedArray(WORK_SIZE * WORK_SIZE)
const CHAR_IDS = new Set<string>(["knight", "mage", "ranger"])

let readyPromise: Promise<void> = Promise.resolve()
let loadToken = 0

function sleep(ms: number): Promise<void> {
  if (ms <= 0) return Promise.resolve()
  return new Promise((resolve) => {
    setTimeout(resolve, ms)
  })
}

function snapshotOf(state: PrototypeState): Snapshot | null {
  if (!state.fg || !state.bg || !state.recipe) return null
  return {
    fg: cloneRaster(state.fg),
    bg: cloneRaster(state.bg),
    recipe: { ...state.recipe },
    x: state.x,
    y: state.y,
    scale: state.scale,
    mask: new Uint8ClampedArray(state.mask),
  }
}

function maskRatio(mask: Uint8ClampedArray): number {
  let painted = 0
  for (const value of mask) if (value > 0) painted += 1
  return Number((painted / mask.length).toFixed(3))
}

function sameMask(a: Uint8ClampedArray, b: Uint8ClampedArray): boolean {
  if (a.length !== b.length) return false
  for (let index = 0; index < a.length; index += 1) if (a[index] !== b[index]) return false
  return true
}

function ranked(state: PrototypeState, mask: Uint8ClampedArray): { candidates: PartId[]; part: PartId | null; hasMask: boolean } {
  const hasMask = maskRatio(mask) > 0
  if (!hasMask || !state.assetId || !state.base || !state.baseHsl || !state.sizes) {
    return { candidates: [], part: null, hasMask }
  }
  const candidates = rankParts(state.assetId, state.base, state.baseHsl, state.sizes, mask)
  return { candidates, part: candidates[0] ?? null, hasMask }
}

function strokePoints(
  from: { x: number; y: number } | null,
  to: { x: number; y: number },
  spacing: number,
): { x: number; y: number }[] {
  if (!from || spacing <= 0) return [to]
  const dx = to.x - from.x
  const dy = to.y - from.y
  const distance = Math.hypot(dx, dy)
  if (distance === 0) return [to]
  const steps = Math.ceil(distance / spacing)
  const points: { x: number; y: number }[] = []
  for (let step = 1; step <= steps; step += 1) {
    const t = step / steps
    points.push({ x: from.x + dx * t, y: from.y + dy * t })
  }
  return points
}

function stampMask(
  mask: Uint8ClampedArray,
  width: number,
  height: number,
  ix: number,
  iy: number,
  radius: number,
  erase: boolean,
): void {
  const x0 = Math.max(0, Math.floor(ix - radius))
  const y0 = Math.max(0, Math.floor(iy - radius))
  const x1 = Math.min(width, Math.ceil(ix + radius))
  const y1 = Math.min(height, Math.ceil(iy + radius))
  const r2 = radius * radius
  for (let y = y0; y < y1; y += 1) {
    for (let x = x0; x < x1; x += 1) {
      const dx = x + 0.5 - ix
      const dy = y + 0.5 - iy
      if (dx * dx + dy * dy <= r2) mask[y * width + x] = erase ? 0 : 255
    }
  }
}

function asCharId(value: string | null | undefined): CharId {
  return value && CHAR_IDS.has(value) ? (value as CharId) : "knight"
}

export const usePrototype = create<PrototypeState>((set, get) => ({
  booted: false,
  mode: "B",
  sessionId: "",
  userId: "",
  teamId: "",
  assetId: null,
  tool: "brush",
  brushSize: BRUSH_DEFAULT,
  base: null,
  baseHsl: null,
  sizes: null,
  fg: null,
  bg: null,
  recipe: null,
  candidates: [],
  part: null,
  variantPart: null,
  image: null,
  x: 0,
  y: 0,
  scale: 1,
  mask: emptyMask(),
  variants: [],
  variantSource: null,
  variantCrop: null,
  selectedVariant: null,
  busy: false,
  failSimulate: false,
  waitPreset: "normal",
  hasMask: false,
  historyTick: 0,
  generationId: 0,
  previewIndex: null,
  generateKind: null,
  generateFailed: false,
  freshVariants: false,
  status: "샘플을 고르세요.",
  events: [],
  history: null,
  cursorX: WORK_SIZE / 2,
  cursorY: WORK_SIZE / 2,
  stroking: false,
  lastDab: null,
  paintTick: 0,

  whenReady: () => readyPromise,

  boot: () => {
    if (get().booted) return
    const identity = createIdentity()
    const sessionId = newSessionId()
    set({ booted: true, userId: identity.user_id, teamId: identity.team_id, sessionId })
    const restored = readSaved()
    if (restored) {
      const id = asCharId(restored.assetId)
      readyPromise = get().selectAsset(id).then(() => {
        set({
          mode: restored.mode,
          failSimulate: restored.failSimulate,
          waitPreset: restored.waitPreset,
          x: restored.x,
          y: restored.y,
          scale: restored.scale,
          events: restored.events,
          tool: restored.mode === "A" ? "move" : "brush",
          status: "이전 기록과 설정을 불러왔습니다. 그림은 처음 원화에서 다시 시작합니다.",
        })
        push(get, set, { event: "session_start", asset_id: get().assetId })
      })
      return
    }
    push(get, set, { event: "session_start", asset_id: null })
    readyPromise = get().selectAsset("knight")
  },

  setMode: (mode) => {
    const state = get()
    if (state.mode === mode) return
    const sessionId = newSessionId()
    set({
      mode,
      sessionId,
      tool: mode === "A" ? "move" : "brush",
      status: mode === "A" ? "A 화면은 전체 다시 만들기만 쓸 수 있습니다." : "B 화면입니다. 부분 재생성을 쓸 수 있습니다.",
    })
    push(get, set, { event: "session_start", asset_id: get().assetId })
  },

  setTool: (tool) => {
    if (get().mode === "A" && tool !== "move") return
    set({ tool })
  },

  setBrushSize: (size) => {
    set({ brushSize: Math.min(BRUSH_MAX, Math.max(BRUSH_MIN, Math.round(size))) })
  },

  setFailSimulate: (on) => set({ failSimulate: on }),

  setWaitPreset: (preset) => set({ waitPreset: preset }),

  setPreviewIndex: (index) => set({ previewIndex: index }),

  cancelGenerate: () => {
    if (!get().busy) return
    set({
      busy: false,
      generationId: get().generationId + 1,
      generateKind: null,
      status: "취소했습니다. 작업판은 그대로입니다.",
    })
  },

  saveSession: () => {
    const storage = sessionStore()
    if (!storage) return
    const state = get()
    writeSession(storage, {
      mode: state.mode,
      assetId: state.assetId,
      events: state.events,
      image: null,
      x: state.x,
      y: state.y,
      scale: state.scale,
      failSimulate: state.failSimulate,
      waitPreset: state.waitPreset,
    })
  },

  selectAsset: async (id) => {
    const token = ++loadToken
    const [base, bg] = await Promise.all([loadCharacter(id), loadEffect(CHARS[id].effect)])
    if (token !== loadToken) return
    const baseHsl = computeHsl(base)
    const sizes = partSizes(id, base, baseHsl)
    const recipe = baseRecipe(id)
    const fg = cloneRaster(base)
    const image = compositeRaster(bg, fg)
    const mask = emptyMask()
    const history = createHistory<Snapshot>({
      fg: cloneRaster(fg),
      bg: cloneRaster(bg),
      recipe: { ...recipe },
      x: 0,
      y: 0,
      scale: 1,
      mask: new Uint8ClampedArray(mask),
    })
    set({
      assetId: id,
      base: cloneRaster(base),
      baseHsl,
      sizes,
      fg,
      bg: cloneRaster(bg),
      recipe,
      image,
      candidates: [],
      part: null,
      variantPart: null,
      x: 0,
      y: 0,
      scale: 1,
      mask,
      history,
      variants: [],
      variantSource: null,
      variantCrop: null,
      selectedVariant: null,
      status: `${CHARS[id].label} 원화가 올라가 있습니다. 고칠 곳을 칠하거나 전체 다시 만들기를 누르세요.`,
      paintTick: get().paintTick + 1,
      hasMask: false,
      historyTick: get().historyTick + 1,
      previewIndex: null,
    })
  },

  setPart: (id) => {
    const state = get()
    if (!state.candidates.includes(id)) return
    set({ part: id })
  },

  fillPart: () => {
    const state = get()
    if (!state.part || !state.assetId || !state.base || !state.baseHsl || !state.history) return
    const area = partArea(state.assetId, state.part, state.base, state.baseHsl)
    const mask = new Uint8ClampedArray(state.mask)
    for (let index = 0; index < mask.length; index += 1) if (area[index]) mask[index] = 255
    const next = ranked({ ...state, mask }, mask)
    set({
      mask,
      ...next,
      status: `${partLabel(state.assetId, state.part)} 자리를 모두 칠했습니다.`,
      paintTick: state.paintTick + 1,
      historyTick: state.historyTick + 1,
    })
    const snap = snapshotOf(get())
    if (snap) get().history?.commit(snap)
  },

  clearMask: () => {
    const state = get()
    if (!state.history || maskRatio(state.mask) === 0) return
    const mask = emptyMask()
    set({
      mask,
      candidates: [],
      part: null,
      hasMask: false,
      status: "칠한 곳을 지웠습니다.",
      paintTick: state.paintTick + 1,
      historyTick: state.historyTick + 1,
    })
    const snap = snapshotOf(get())
    if (snap) get().history?.commit(snap)
  },

  generateFull: async (options) => {
    const state = get()
    if (!state.image || !state.base || !state.baseHsl || !state.assetId || state.busy) return
    const delay = waitMs(get().waitPreset, options?.delayMs)
    const generationId = get().generationId + 1
    const started = Date.now()
    set({ busy: true, generationId, generateKind: "full", generateFailed: false, selectedVariant: null, status: "변형 3개를 만드는 중" })
    await sleep(delay)
    if (get().generationId !== generationId) return
    const latency = Date.now() - started
    const fail = get().failSimulate && Math.random() < 0.3
    if (fail || !get().base || !get().baseHsl || !get().assetId) {
      set({ busy: false, generateKind: null, generateFailed: true, variants: [], variantSource: null, variantCrop: null, selectedVariant: null, status: "생성하지 못했습니다. 다시 누르면 새로 만듭니다." })
      push(get, set, { event: "asset_generate", success: false, latency_ms: latency, n_variants: 0, kind: "full" })
      return
    }
    const rng = mulberry32((Date.now() + delay) >>> 0)
    const variants: Variant[] = []
    for (let index = 0; index < 3; index += 1) {
      const made = makeFullVariant(get().assetId as CharId, get().base as Raster, get().baseHsl as Hsl, rng)
      const bg = cloneRaster(await loadEffect(made.recipe.effect))
      const label = made.changed.slice(0, 2).join(", ") || "원래 색"
      variants.push({
        fg: made.fg,
        bg,
        recipe: made.recipe,
        image: compositeRaster(bg, made.fg),
        label,
        sub: `${EFFECT_NAMES[made.recipe.effect]}, 바뀐 곳 ${made.changed.length}곳`,
      })
    }
    if (get().generationId !== generationId) return
    set({
      busy: false,
      generateKind: null,
      variants,
      variantSource: "full",
      variantPart: null,
      variantCrop: null,
      selectedVariant: null,
      freshVariants: true,
      status: "변형 3개를 만들었습니다. 1, 2, 3 키나 클릭으로 고르세요.",
    })
    push(get, set, { event: "asset_generate", success: true, latency_ms: latency, n_variants: 3, kind: "full" })
  },

  selectVariant: (index) => {
    const state = get()
    const chosen = state.variants[index]
    if (!chosen || !state.variantSource || !state.history) return
    const source = state.variantSource
    const mask = source === "region" ? emptyMask() : new Uint8ClampedArray(state.mask)
    const next = source === "region" ? { candidates: [] as PartId[], part: null, hasMask: false } : ranked(state, mask)
    set({
      fg: cloneRaster(chosen.fg),
      bg: cloneRaster(chosen.bg),
      recipe: { ...chosen.recipe },
      image: cloneRaster(chosen.image),
      mask,
      selectedVariant: index,
      paintTick: state.paintTick + 1,
      status: source === "region" ? "칠한 부분만 바꿨습니다." : "변형을 골랐습니다.",
      ...next,
      historyTick: state.historyTick + 1,
      previewIndex: null,
      freshVariants: false,
    })
    const snap = snapshotOf(get())
    if (snap) get().history?.commit(snap)
    push(get, set, { event: "variant_select", variant_index: index, source })
  },

  beginStroke: () => {
    if (get().mode !== "B" || !get().image || get().tool === "move") return
    set({ stroking: true, lastDab: null })
  },

  dab: (boardX, boardY) => {
    const state = get()
    if (state.mode !== "B" || !state.image || state.tool === "move") return
    const ix = (boardX - state.x) / state.scale
    const iy = (boardY - state.y) / state.scale
    const radius = state.brushSize / 2
    for (const point of strokePoints(state.lastDab, { x: ix, y: iy }, state.brushSize / 4)) {
      stampMask(state.mask, state.image.width, state.image.height, point.x, point.y, radius, state.tool === "eraser")
    }
    set({
      lastDab: { x: ix, y: iy },
      paintTick: state.paintTick + 1,
      cursorX: boardX,
      cursorY: boardY,
    })
  },

  endStroke: () => {
    const state = get()
    if (!state.stroking) {
      set({ lastDab: null })
      return
    }
    const previous = state.history?.current.mask
    const changed = previous ? !sameMask(previous, state.mask) : false
    if (changed) {
      const snap = snapshotOf(state)
      if (snap) state.history?.commit(snap)
    }
    const next = ranked(state, state.mask)
    set({
      stroking: false,
      lastDab: null,
      status: changed ? "고칠 부분을 칠했습니다." : state.status,
      ...next,
      historyTick: changed ? state.historyTick + 1 : state.historyTick,
    })
  },

  generateRegion: async (options) => {
    const state = get()
    if (state.mode !== "B" || !state.image || !state.fg || !state.bg || !state.recipe || !state.base || !state.baseHsl || !state.assetId || state.busy) return
    if (!state.part) {
      set({ status: "먼저 고칠 부분을 칠해 주세요." })
      return
    }
    const delay = waitMs(get().waitPreset, options?.delayMs)
    const ratio = maskRatio(state.mask)
    const mask = new Uint8ClampedArray(state.mask)
    const part = state.part
    const generationId = get().generationId + 1
    const started = Date.now()
    set({ busy: true, generationId, generateKind: "region", generateFailed: false, variantPart: part, selectedVariant: null, status: `${partLabel(state.assetId, part)}을 다시 만드는 중` })
    await sleep(delay)
    if (get().generationId !== generationId) return
    const latency = Date.now() - started
    const current = get()
    if (!current.fg || !current.bg || !current.recipe || !current.base || !current.baseHsl || !current.assetId) return
    const rng = mulberry32((Date.now() + 17) >>> 0)
    const picks = pickRegionOptions(optionNames(current.assetId, part).length, current.recipe[part], 3, rng)
    const weights = featherWeights(mask, WORK_SIZE)
    const variants: Variant[] = []
    for (const pick of picks) {
      const recipe = { ...current.recipe, [part]: pick }
      let fg = current.fg
      let bg = current.bg
      if (part === "effect") bg = blendRaster(current.bg, await loadEffect(pick), weights)
      else fg = recolor(current.assetId, part, pick, current.base, current.baseHsl, current.fg, weights)
      variants.push({
        fg,
        bg,
        recipe,
        image: compositeRaster(bg, fg),
        label: optionNames(current.assetId, part)[pick],
        sub: `${partLabel(current.assetId, part)}만 바뀜`,
      })
    }
    if (get().generationId !== generationId) return
    set({
      busy: false,
      generateKind: null,
      variants,
      variantSource: "region",
      variantPart: part,
      variantCrop: part === "effect" ? null : maskCrop(mask, WORK_SIZE),
      selectedVariant: null,
      freshVariants: true,
      status: "칠한 부분의 변형 3개를 만들었습니다. 1, 2, 3 키나 클릭으로 고르세요.",
    })
    push(get, set, { event: "region_regenerate", success: true, latency_ms: latency, mask_ratio: ratio })
  },

  nudge: (dx, dy) => {
    if (!get().image) return
    set({ x: get().x + dx, y: get().y + dy, paintTick: get().paintTick + 1 })
  },

  scaleBy: (factor) => {
    const state = get()
    if (!state.image) return
    const next = clampScale(state.scale * factor)
    const centerX = state.x + (state.image.width * state.scale) / 2
    const centerY = state.y + (state.image.height * state.scale) / 2
    set({
      scale: next,
      x: centerX - (state.image.width * next) / 2,
      y: centerY - (state.image.height * next) / 2,
      paintTick: state.paintTick + 1,
    })
  },

  setGeometry: (x, y, scale) => {
    set({ x, y, scale: clampScale(scale), paintTick: get().paintTick + 1 })
  },

  commitTransform: (payload) => {
    const state = get()
    if (!state.history || !state.image) return
    if (payload.kind === "move" && payload.dx === 0 && payload.dy === 0) return
    if (payload.kind === "scale" && payload.scale === 1) return
    const snap = snapshotOf(state)
    if (!snap) return
    state.history.commit(snap)
    push(get, set, {
      event: "canvas_transform",
      kind: payload.kind,
      dx: payload.dx,
      dy: payload.dy,
      scale: payload.scale,
    })
    set({ status: payload.kind === "move" ? "위치를 옮겼습니다." : "크기를 바꿨습니다.", historyTick: get().historyTick + 1 })
  },

  undo: () => {
    const history = get().history
    if (!history?.undo()) {
      set({ status: "더 되돌릴 단계가 없습니다." })
      return
    }
    restore(set, history.current, get())
    push(get, set, { event: "undo", depth: history.depth() })
    set({ status: "되돌렸습니다.", variants: [], variantCrop: null, selectedVariant: null, historyTick: get().historyTick + 1, previewIndex: null })
  },

  redo: () => {
    const history = get().history
    if (!history?.redo()) {
      set({ status: "다시 적용할 단계가 없습니다." })
      return
    }
    restore(set, history.current, get())
    push(get, set, { event: "redo", depth: history.depth() })
    set({ status: "다시 적용했습니다.", variants: [], variantCrop: null, selectedVariant: null, historyTick: get().historyTick + 1, previewIndex: null })
  },

  markExported: () => {
    if (!get().image) return
    push(get, set, { event: "asset_export", width: WORK_SIZE, height: WORK_SIZE })
    set({ status: "PNG로 저장했습니다." })
  },

  clearLog: () => {
    set({ events: [], status: "로그를 지웠습니다." })
    try {
      sessionStore()?.removeItem(SESSION_KEY)
    } catch {
      /* 저장본을 지우지 못해도 기록은 비운다. */
    }
  },

  moveCursor: (dx, dy) => {
    const state = get()
    set({
      cursorX: clampWork(state.cursorX + dx),
      cursorY: clampWork(state.cursorY + dy),
      paintTick: state.paintTick + 1,
    })
  },
}))

function waitMs(preset: WaitPreset, delayMs?: number): number {
  if (delayMs != null) return delayMs
  if (preset === "5") return 5000
  if (preset === "15") return 15000
  return 600 + Math.floor(Math.random() * 601)
}

function sessionStore(): Storage | null {
  try {
    return typeof sessionStorage === "undefined" ? null : sessionStorage
  } catch {
    return null
  }
}

function readSaved() {
  const storage = sessionStore()
  if (!storage) return null
  try {
    const raw = storage.getItem(SESSION_KEY)
    return raw ? parseSession(raw) : null
  } catch {
    return null
  }
}

function clampScale(value: number): number {
  return Math.min(4, Math.max(0.2, value))
}

function clampWork(value: number): number {
  return Math.min(WORK_SIZE, Math.max(0, value))
}

function restore(
  set: (partial: Partial<PrototypeState>) => void,
  snap: Snapshot,
  state: PrototypeState,
): void {
  const mask = new Uint8ClampedArray(snap.mask)
  const next = ranked(state, mask)
  set({
    fg: cloneRaster(snap.fg),
    bg: cloneRaster(snap.bg),
    recipe: { ...snap.recipe },
    image: compositeRaster(snap.bg, snap.fg),
    x: snap.x,
    y: snap.y,
    scale: snap.scale,
    mask,
    ...next,
    paintTick: state.paintTick + 1,
  })
}

function push(
  get: () => PrototypeState,
  set: (partial: Partial<PrototypeState>) => void,
  fields: EventFields,
): void {
  const state = get()
  const event = buildEvent(
    {
      user_id: state.userId,
      team_id: state.teamId,
      group: state.mode,
      session_id: state.sessionId,
    },
    fields,
  )
  set({ events: [...get().events, event] })
}

export function resetPrototype(): void {
  loadToken += 1
  readyPromise = Promise.resolve()
  usePrototype.setState({
    booted: false,
    mode: "B",
    sessionId: "",
    userId: "",
    teamId: "",
    assetId: null,
    tool: "brush",
    brushSize: BRUSH_DEFAULT,
    base: null,
    baseHsl: null,
    sizes: null,
    fg: null,
    bg: null,
    recipe: null,
    candidates: [],
    part: null,
    variantPart: null,
    image: null,
    x: 0,
    y: 0,
    scale: 1,
    mask: emptyMask(),
    variants: [],
    variantSource: null,
    variantCrop: null,
    selectedVariant: null,
    busy: false,
    failSimulate: false,
    waitPreset: "normal",
    hasMask: false,
    historyTick: 0,
    generationId: 0,
    previewIndex: null,
    generateKind: null,
    generateFailed: false,
    freshVariants: false,
    status: "샘플을 고르세요.",
    events: [],
    history: null,
    cursorX: WORK_SIZE / 2,
    cursorY: WORK_SIZE / 2,
    stroking: false,
    lastDab: null,
    paintTick: 0,
  })
}
