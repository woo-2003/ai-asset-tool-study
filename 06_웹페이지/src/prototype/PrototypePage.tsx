import { useEffect, useState } from "react"
import { useNavigate } from "react-router-dom"
import { ArrowLeft } from "lucide-react"
import { CanvasStage } from "./components/CanvasStage"
import { HelpOverlay } from "./components/HelpOverlay"
import { LogPanel } from "./components/LogPanel"
import { ShortcutDialog, ToolRail, TopActions } from "./components/Toolbar"
import { VariantPanel } from "./components/VariantPanel"
import { usePrototype } from "./store"

export function PrototypePage() {
  const boot = usePrototype((state) => state.boot)
  const status = usePrototype((state) => state.status)
  const mode = usePrototype((state) => state.mode)
  const setMode = usePrototype((state) => state.setMode)
  const [shortcuts, setShortcuts] = useState(false)
  const navigate = useNavigate()

  useEffect(() => {
    boot()
  }, [boot])

  useEffect(() => {
    document.title = "부분 재생성 시제품 | 정우영 포트폴리오"
  }, [])

  useEffect(() => {
    const openShortcuts = () => setShortcuts(true)
    window.addEventListener("prototype-shortcuts", openShortcuts)
    const acc = { dx: 0, dy: 0, scale: 1, kind: "move" as "move" | "scale", timer: 0, dirty: false }
    let spaceDown = false

    const flush = () => {
      window.clearTimeout(acc.timer)
      if (!acc.dirty) return
      usePrototype.getState().commitTransform({ kind: acc.kind, dx: acc.dx, dy: acc.dy, scale: acc.scale })
      acc.dx = 0
      acc.dy = 0
      acc.scale = 1
      acc.dirty = false
    }

    const queueMove = (dx: number, dy: number) => {
      if (acc.dirty && acc.kind !== "move") flush()
      usePrototype.getState().nudge(dx, dy)
      acc.kind = "move"
      acc.dx += dx
      acc.dy += dy
      acc.scale = 1
      acc.dirty = true
      window.clearTimeout(acc.timer)
      acc.timer = window.setTimeout(flush, 400)
    }

    const queueScale = (factor: number) => {
      const base = acc.dirty && acc.kind === "scale" ? acc.scale : 1
      if (acc.dirty && acc.kind !== "scale") flush()
      usePrototype.getState().scaleBy(factor)
      acc.kind = "scale"
      acc.dx = 0
      acc.dy = 0
      acc.scale = Number((base * factor).toFixed(3))
      acc.dirty = true
      window.clearTimeout(acc.timer)
      acc.timer = window.setTimeout(flush, 400)
    }

    const onKeyDown = (event: KeyboardEvent) => {
      if (document.querySelector(".modal")) return
      const key = event.key.toLowerCase()
      if (event.ctrlKey || event.metaKey) {
        if (key === "z") {
          event.preventDefault()
          flush()
          if (event.shiftKey) usePrototype.getState().redo()
          else usePrototype.getState().undo()
        } else if (key === "y") {
          event.preventDefault()
          flush()
          usePrototype.getState().redo()
        }
        return
      }
      const state = usePrototype.getState()
      if (event.key === "?") {
        event.preventDefault()
        setShortcuts(true)
        return
      }
      if (event.key === "Escape") {
        event.preventDefault()
        usePrototype.getState().cancelGenerate()
        return
      }
      if (event.key === "Enter" && event.target instanceof HTMLElement && event.target.tagName !== "BUTTON" && event.target.tagName !== "SELECT") {
        event.preventDefault()
        flush()
        void state.generateRegion()
        return
      }
      if (event.key === "1" || event.key === "2" || event.key === "3") {
        const index = Number(event.key) - 1
        if (state.variants[index]) {
          event.preventDefault()
          flush()
          state.selectVariant(index)
        }
        return
      }
      if (key === "b") state.setTool("brush")
      else if (key === "e") state.setTool("eraser")
      else if (key === "v") state.setTool("move")
      else if (event.key === "[") state.setBrushSize(state.brushSize - 4)
      else if (event.key === "]") state.setBrushSize(state.brushSize + 4)
      else if (event.key === "+" || event.key === "=") queueScale(1.1)
      else if (event.key === "-") queueScale(0.9)
      else if (event.key.startsWith("Arrow")) {
        const moveStep = event.shiftKey ? 10 : 1
        const brushStep = event.shiftKey ? 16 : 4
        const step = state.tool === "move" ? moveStep : brushStep
        const dx = event.key === "ArrowLeft" ? -step : event.key === "ArrowRight" ? step : 0
        const dy = event.key === "ArrowUp" ? -step : event.key === "ArrowDown" ? step : 0
        const canvasFocused = document.activeElement?.getAttribute("aria-label")?.startsWith("작업판")
        if (state.tool === "move") {
          event.preventDefault()
          queueMove(dx, dy)
        } else if (canvasFocused && state.mode === "B") {
          event.preventDefault()
          state.moveCursor(dx, dy)
          if (spaceDown) state.dab(usePrototype.getState().cursorX, usePrototype.getState().cursorY)
        }
      } else if (event.key === " " && state.mode === "B" && state.tool !== "move") {
        const canvasFocused = document.activeElement?.getAttribute("aria-label")?.startsWith("작업판")
        if (!canvasFocused) return
        event.preventDefault()
        if (!spaceDown) state.beginStroke()
        spaceDown = true
        state.dab(state.cursorX, state.cursorY)
      }
    }

    const onKeyUp = (event: KeyboardEvent) => {
      if (event.key === " ") {
        spaceDown = false
        usePrototype.getState().endStroke()
      }
    }

    window.addEventListener("keydown", onKeyDown)
    window.addEventListener("keyup", onKeyUp)
    return () => {
      flush()
      window.removeEventListener("prototype-shortcuts", openShortcuts)
      window.removeEventListener("keydown", onKeyDown)
      window.removeEventListener("keyup", onKeyUp)
    }
  }, [])

  useEffect(() => {
    let timer = 0
    const save = () => {
      window.clearTimeout(timer)
      timer = window.setTimeout(() => usePrototype.getState().saveSession(), 300)
    }
    const unsub = usePrototype.subscribe(save)
    return () => {
      unsub()
      window.clearTimeout(timer)
    }
  }, [])

  return (
    <div className={mode === "A" ? "prototype mode-a" : "prototype"}>
      <header className="proto-top">
        <div className="proto-left">
          <a
            href="/"
            className="back-link"
            onClick={(event) => {
              if (event.metaKey || event.ctrlKey || event.shiftKey || event.altKey || event.button !== 0) return
              const idx = window.history.state?.idx
              if (typeof idx === "number" && idx > 0) {
                event.preventDefault()
                navigate(-1)
              }
            }}
          >
            <ArrowLeft size={16} aria-hidden="true" />
            포트폴리오로
          </a>
          <h1>부분 재생성 시제품</h1>
          <span className="mock-badge">모의 생성</span>
        </div>
        <div className="modes" role="group" aria-label="비교 화면">
          <button type="button" aria-pressed={mode === "A"} onClick={() => setMode("A")}>
            A 전체 재생성
          </button>
          <button type="button" aria-pressed={mode === "B"} onClick={() => setMode("B")}>
            B 부분 재생성
          </button>
        </div>
        <TopActions />
      </header>
      <main className="workspace">
        <ToolRail />
        <div className="stage-col">
          <CanvasStage />
          <HelpOverlay />
          <p className="status" aria-live="polite">
            {status}
          </p>
          <LogPanel />
        </div>
        <VariantPanel />
      </main>
      {shortcuts && <ShortcutDialog onClose={() => setShortcuts(false)} />}
    </div>
  )
}
