import { Brush, Download, Eraser, HelpCircle, Move, Redo2, Undo2 } from "lucide-react"
import { downloadBoard } from "../paint"
import { BRUSH_MAX, BRUSH_MIN, usePrototype, type Tool } from "../store"

const TOOLS: Array<{ id: Tool; label: string }> = [
  { id: "move", label: "옮기기" },
  { id: "brush", label: "브러시" },
  { id: "eraser", label: "지우개" },
]

export function ToolRail() {
  const tool = usePrototype((state) => state.tool)
  const setTool = usePrototype((state) => state.setTool)
  const mode = usePrototype((state) => state.mode)
  const tools = mode === "A" ? TOOLS.filter((item) => item.id === "move") : TOOLS

  return (
    <nav className="toolrail" aria-label="도구">
      {tools.map((item) => (
        <button
          key={item.id}
          type="button"
          className="tool"
          aria-pressed={tool === item.id}
          aria-label={item.id === "move" ? "옮기기 (V)" : item.id === "brush" ? "브러시 (B)" : "지우개 (E)"}
          onClick={() => setTool(item.id)}
        >
          {item.id === "move" ? <Move size={20} aria-hidden="true" /> : item.id === "brush" ? <Brush size={20} aria-hidden="true" /> : <Eraser size={20} aria-hidden="true" />}
          <span>{item.label}</span>
        </button>
      ))}
    </nav>
  )
}

export function TopActions() {
  const undo = usePrototype((state) => state.undo)
  const redo = usePrototype((state) => state.redo)
  const historyTick = usePrototype((state) => state.historyTick)
  const history = usePrototype((state) => state.history)
  const image = usePrototype((state) => state.image)
  const markExported = usePrototype((state) => state.markExported)
  const busy = usePrototype((state) => state.busy)
  void historyTick
  return (
    <div className="top-actions">
      <button type="button" className="icon-btn" aria-label="되돌리기 (Ctrl+Z)" disabled={!(history?.canUndo() ?? false) || busy} onClick={undo}>
        <Undo2 size={20} aria-hidden="true" />
      </button>
      <button type="button" className="icon-btn" aria-label="다시하기 (Ctrl+Y)" disabled={!(history?.canRedo() ?? false) || busy} onClick={redo}>
        <Redo2 size={20} aria-hidden="true" />
      </button>
      <button type="button" className="icon-btn" aria-label="단축키 도움말 (?)" onClick={() => window.dispatchEvent(new Event("prototype-shortcuts"))}>
        <HelpCircle size={20} aria-hidden="true" />
      </button>
      <button
        type="button"
        className="export-btn"
        aria-label="PNG 내보내기"
        disabled={!image || busy}
        onClick={() => {
          if (!image) return
          downloadBoard(image)
          markExported()
        }}
      >
        <Download size={18} aria-hidden="true" />
        <span>PNG 내보내기</span>
      </button>
    </div>
  )
}

export function BrushSizeBar() {
  const tool = usePrototype((state) => state.tool)
  const brushSize = usePrototype((state) => state.brushSize)
  const setBrushSize = usePrototype((state) => state.setBrushSize)
  const mode = usePrototype((state) => state.mode)
  if (mode === "A" || tool === "move") return null
  return (
    <label className="brush-bar">
      브러시 크기
      <input
        type="range"
        min={BRUSH_MIN}
        max={BRUSH_MAX}
        value={brushSize}
        aria-label="브러시 크기"
        onChange={(event) => setBrushSize(Number(event.target.value))}
      />
      <span>{brushSize}px</span>
    </label>
  )
}

export function ShortcutDialog({ onClose }: { onClose: () => void }) {
  return (
    <div className="modal" role="dialog" aria-modal="true" aria-labelledby="shortcut-title">
      <div className="modal-card">
        <h2 id="shortcut-title">단축키</h2>
        <ul>
          <li>1 / 2 / 3 결과 고르기</li>
          <li>B 브러시, E 지우개, V 옮기기</li>
          <li>[ ] 브러시 크기 (16~160px)</li>
          <li>캔버스에 포커스 후 화살표로 커서, Space로 칠하기</li>
          <li>옮기기 도구에서 화살표 1px, Shift+화살표 10px</li>
          <li>+ / − 크기 10%</li>
          <li>Enter 이 부분만 다시 만들기</li>
          <li>Ctrl+Z 되돌리기, Ctrl+Shift+Z 또는 Ctrl+Y 다시하기</li>
          <li>Esc 생성 취소</li>
        </ul>
        <button type="button" onClick={onClose} autoFocus>
          닫기
        </button>
      </div>
    </div>
  )
}
