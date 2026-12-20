import { useEffect, useState } from "react"
import { Brush, Sparkles, X } from "lucide-react"
import { partLabel, type PartId } from "../characters"
import { usePrototype } from "../store"

function useElapsed(busy: boolean) {
  const [elapsed, setElapsed] = useState(0)
  useEffect(() => {
    if (!busy) {
      setElapsed(0)
      return
    }
    const started = Date.now()
    const timer = window.setInterval(() => setElapsed((Date.now() - started) / 1000), 100)
    return () => window.clearInterval(timer)
  }, [busy])
  return elapsed
}

export function ContextBar() {
  const mode = usePrototype((state) => state.mode)
  const busy = usePrototype((state) => state.busy)
  const generateKind = usePrototype((state) => state.generateKind)
  const hasMask = usePrototype((state) => state.hasMask)
  const part = usePrototype((state) => state.part)
  const variantPart = usePrototype((state) => state.variantPart)
  const candidates = usePrototype((state) => state.candidates)
  const assetId = usePrototype((state) => state.assetId)
  const setPart = usePrototype((state) => state.setPart)
  const fillPart = usePrototype((state) => state.fillPart)
  const clearMask = usePrototype((state) => state.clearMask)
  const generateRegion = usePrototype((state) => state.generateRegion)
  const cancelGenerate = usePrototype((state) => state.cancelGenerate)
  const elapsed = useElapsed(busy)

  if (busy && generateKind) {
    const label = generateKind === "region" && assetId && variantPart
      ? `${partLabel(assetId, variantPart)}을 다시 만드는 중`
      : "전체를 다시 만드는 중"
    return (
      <div className="context busy">
        <span className="dot" aria-hidden="true" />
        <span>
          {label} <span className="elapsed">{elapsed.toFixed(1)}초</span>
        </span>
        {generateKind === "region" ? (
          <button type="button" className="ghost" onClick={cancelGenerate}>
            취소 (Esc)
          </button>
        ) : null}
      </div>
    )
  }

  if (mode === "A") {
    return (
      <div className="context hint">
        <span>A 화면은 전체 다시 만들기만 쓸 수 있습니다.</span>
      </div>
    )
  }

  if (!hasMask) {
    return (
      <div className="context hint">
        <Brush size={18} aria-hidden="true" />
        <span>고칠 부위를 브러시로 칠해 보세요. 예: 머리, 눈, 옷, 무기, 배경</span>
      </div>
    )
  }

  const label = assetId && part ? partLabel(assetId, part) : "알 수 없는 곳"

  return (
    <div className="context ready">
      {assetId && part && candidates.length > 1 ? (
        <label className="chip">
          칠한 곳
          <select
            aria-label="칠한 부위 고르기"
            value={part}
            onChange={(event) => setPart(event.target.value as PartId)}
          >
            {candidates.map((id) => (
              <option key={id} value={id}>
                {partLabel(assetId, id)}
              </option>
            ))}
          </select>
        </label>
      ) : (
        <span className="chip">
          칠한 곳 <span className="part-name">{label}</span>
        </span>
      )}
      <button type="button" className="primary" disabled={busy || !part} onClick={() => void generateRegion()}>
        <Sparkles size={18} aria-hidden="true" />
        이 부분만 다시 만들기
      </button>
      {part && assetId ? (
        <button type="button" className="ghost" disabled={busy} onClick={fillPart}>
          <Brush size={16} aria-hidden="true" />
          {label} 전체 칠하기
        </button>
      ) : null}
      <button type="button" className="ghost" disabled={busy} onClick={clearMask}>
        <X size={16} aria-hidden="true" />
        지우기
      </button>
    </div>
  )
}
