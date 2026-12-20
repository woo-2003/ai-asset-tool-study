import { useEffect, useRef, useState } from "react"
import { rasterCanvas } from "../paint"
import { WORK_SIZE } from "../raster"
import { usePrototype } from "../store"
import { ContextBar } from "./ContextBar"
import { BrushSizeBar } from "./Toolbar"

type Drag =
  | { kind: "move"; originX: number; originY: number; pointerX: number; pointerY: number }
  | { kind: "scale"; originScale: number; centerX: number; centerY: number; startDist: number }
  | null

export function CanvasStage() {
  const canvasRef = useRef<HTMLCanvasElement>(null)
  const dragRef = useRef<Drag>(null)
  const pointerOver = useRef(false)
  const keyFocus = useRef(false)
  const lastPointer = useRef(false)
  const [hatch, setHatch] = useState(0)
  const [cursorVisible, setCursorVisible] = useState(false)
  const image = usePrototype((state) => state.image)
  const x = usePrototype((state) => state.x)
  const y = usePrototype((state) => state.y)
  const scale = usePrototype((state) => state.scale)
  const mask = usePrototype((state) => state.mask)
  const tool = usePrototype((state) => state.tool)
  const brushSize = usePrototype((state) => state.brushSize)
  const cursorX = usePrototype((state) => state.cursorX)
  const cursorY = usePrototype((state) => state.cursorY)
  const paintTick = usePrototype((state) => state.paintTick)
  const mode = usePrototype((state) => state.mode)
  const previewIndex = usePrototype((state) => state.previewIndex)
  const busy = usePrototype((state) => state.busy)
  const generateKind = usePrototype((state) => state.generateKind)
  const variants = usePrototype((state) => state.variants)

  useEffect(() => {
    const canvas = canvasRef.current
    if (!canvas) return
    canvas.width = WORK_SIZE
    canvas.height = WORK_SIZE
    const context = canvas.getContext("2d")
    if (!context) return
    context.setTransform(1, 0, 0, 1, 0, 0)
    context.clearRect(0, 0, WORK_SIZE, WORK_SIZE)
    const preview = usePrototype.getState().previewIndex
    const shown = preview != null ? usePrototype.getState().variants[preview]?.image ?? image : image
    if (!shown) return
    context.drawImage(rasterCanvas(shown), x, y, shown.width * scale, shown.height * scale)
    if (mode === "B" && preview == null) {
      context.drawImage(maskOverlay(mask, shown.width, shown.height), x, y, shown.width * scale, shown.height * scale)
    }
    if (tool === "move") {
      const width = shown.width * scale
      const height = shown.height * scale
      context.strokeStyle = "#41d1ff"
      context.lineWidth = 2
      context.strokeRect(x, y, width, height)
      for (const [hx, hy] of [
        [x, y],
        [x + width, y],
        [x, y + height],
        [x + width, y + height],
      ]) {
        context.fillStyle = "#ffffff"
        context.fillRect(hx - 5, hy - 5, 10, 10)
        context.strokeRect(hx - 5, hy - 5, 10, 10)
      }
    } else if (mode === "B" && cursorVisible) {
      context.beginPath()
      context.arc(cursorX, cursorY, brushSize / 2, 0, Math.PI * 2)
      context.strokeStyle = "#ffffff"
      context.lineWidth = 2
      context.stroke()
    }
    if (busy && generateKind) {
      const reduce = window.matchMedia("(prefers-reduced-motion: reduce)").matches
      const offset = reduce ? 0 : (performance.now() / 40) % 16
      context.save()
      if (generateKind === "full") {
        context.fillStyle = "rgba(11,13,17,0.4)"
        context.fillRect(0, 0, WORK_SIZE, WORK_SIZE)
      }
      const hatchCanvas = document.createElement("canvas")
      hatchCanvas.width = WORK_SIZE
      hatchCanvas.height = WORK_SIZE
      const hatchContext = hatchCanvas.getContext("2d")
      if (hatchContext) {
        hatchContext.strokeStyle = "rgba(255,255,255,0.45)"
        hatchContext.lineWidth = 2
        for (let line = -WORK_SIZE; line < WORK_SIZE * 2; line += 16) {
          hatchContext.beginPath()
          hatchContext.moveTo(line + offset, 0)
          hatchContext.lineTo(line + offset + WORK_SIZE, WORK_SIZE)
          hatchContext.stroke()
        }
        if (generateKind === "region" && shown) {
          hatchContext.globalCompositeOperation = "destination-in"
          hatchContext.drawImage(maskOverlay(mask, shown.width, shown.height), x, y, shown.width * scale, shown.height * scale)
        }
        context.drawImage(hatchCanvas, 0, 0)
      }
      context.restore()
      if (!reduce) requestAnimationFrame(() => setHatch((value) => value + 1))
    }
  }, [image, x, y, scale, mask, tool, brushSize, cursorX, cursorY, paintTick, mode, previewIndex, busy, generateKind, hatch, cursorVisible, variants])

  function boardPoint(clientX: number, clientY: number, canvas: HTMLCanvasElement) {
    const rect = canvas.getBoundingClientRect()
    return {
      x: ((clientX - rect.left) / rect.width) * WORK_SIZE,
      y: ((clientY - rect.top) / rect.height) * WORK_SIZE,
    }
  }

  return (
    <div className="stage">
      <BrushSizeBar />
      <div className="stage-square">
        {previewIndex != null ? <p className="peek">결과 {previewIndex + 1} 미리 보기</p> : null}
        <canvas
          ref={canvasRef}
          tabIndex={0}
          aria-label="작업판. 포커스 후 화살표로 커서를 옮기고 스페이스로 칠합니다."
          onPointerEnter={() => {
            pointerOver.current = true
            setCursorVisible(true)
          }}
          onPointerLeave={() => {
            pointerOver.current = false
            setCursorVisible(keyFocus.current)
          }}
          onFocus={() => {
            keyFocus.current = !lastPointer.current
            setCursorVisible(pointerOver.current || keyFocus.current)
          }}
          onBlur={() => {
            keyFocus.current = false
            lastPointer.current = false
            setCursorVisible(pointerOver.current)
          }}
          onKeyDown={() => {
            lastPointer.current = false
            keyFocus.current = true
            setCursorVisible(true)
          }}
          onPointerDown={(event) => {
            lastPointer.current = true
            keyFocus.current = false
            if (!image || usePrototype.getState().busy) return
            const point = boardPoint(event.clientX, event.clientY, event.currentTarget)
            const state = usePrototype.getState()
            event.currentTarget.setPointerCapture(event.pointerId)
            event.currentTarget.focus()
            if (state.tool === "move") {
              const handle = hitHandle(point.x, point.y, state.x, state.y, image.width * state.scale, image.height * state.scale)
              if (handle) {
                const centerX = state.x + (image.width * state.scale) / 2
                const centerY = state.y + (image.height * state.scale) / 2
                dragRef.current = {
                  kind: "scale",
                  originScale: state.scale,
                  centerX,
                  centerY,
                  startDist: Math.max(8, Math.hypot(point.x - centerX, point.y - centerY)),
                }
              } else {
                dragRef.current = { kind: "move", originX: state.x, originY: state.y, pointerX: point.x, pointerY: point.y }
              }
            } else {
              state.beginStroke()
              state.dab(point.x, point.y)
            }
          }}
          onPointerMove={(event) => {
            const drag = dragRef.current
            const canvas = event.currentTarget
            const native = event.nativeEvent
            const coalesced = native.getCoalescedEvents?.() ?? []
            const samples = coalesced.length > 0 ? coalesced : [native]
            const last = samples[samples.length - 1]
            const point = boardPoint(last.clientX, last.clientY, canvas)
            const state = usePrototype.getState()
            if (!drag) {
              if (state.stroking) {
                for (const sample of samples) {
                  const dabPoint = boardPoint(sample.clientX, sample.clientY, canvas)
                  state.dab(dabPoint.x, dabPoint.y)
                }
              } else {
                state.moveCursor(point.x - state.cursorX, point.y - state.cursorY)
              }
              return
            }
            if (!state.image) return
            if (drag.kind === "move") {
              state.setGeometry(drag.originX + (point.x - drag.pointerX), drag.originY + (point.y - drag.pointerY), state.scale)
            } else {
              const dist = Math.max(8, Math.hypot(point.x - drag.centerX, point.y - drag.centerY))
              const next = drag.originScale * (dist / drag.startDist)
              state.setGeometry(
                drag.centerX - (state.image.width * next) / 2,
                drag.centerY - (state.image.height * next) / 2,
                next,
              )
            }
          }}
          onPointerUp={() => {
            const drag = dragRef.current
            dragRef.current = null
            const state = usePrototype.getState()
            if (!drag) {
              state.endStroke()
              return
            }
            if (drag.kind === "move") {
              state.commitTransform({ kind: "move", dx: state.x - drag.originX, dy: state.y - drag.originY, scale: 1 })
            } else {
              const factor = Number((state.scale / drag.originScale).toFixed(3))
              state.commitTransform({ kind: "scale", dx: 0, dy: 0, scale: factor || 1 })
            }
          }}
        />
      </div>
      <ContextBar />
    </div>
  )
}

function hitHandle(px: number, py: number, left: number, top: number, width: number, height: number): boolean {
  const points = [
    [left, top],
    [left + width, top],
    [left, top + height],
    [left + width, top + height],
  ]
  return points.some(([hx, hy]) => Math.hypot(px - hx, py - hy) <= 12)
}

function maskOverlay(mask: Uint8ClampedArray, width: number, height: number): HTMLCanvasElement {
  const canvas = document.createElement("canvas")
  canvas.width = width
  canvas.height = height
  const context = canvas.getContext("2d")
  if (!context) return canvas
  const pixels = new Uint8ClampedArray(width * height * 4)
  for (let index = 0; index < mask.length; index += 1) {
    if (mask[index] === 0) continue
    const x = index % width
    const y = Math.floor(index / width)
    const offset = index * 4
    const hatch = (x + y) % 8 < 2
    pixels[offset] = hatch ? 65 : 61
    pixels[offset + 1] = hatch ? 209 : 107
    pixels[offset + 2] = hatch ? 255 : 234
    pixels[offset + 3] = hatch ? 210 : 90
  }
  context.putImageData(new ImageData(pixels, width, height), 0, 0)
  return canvas
}
