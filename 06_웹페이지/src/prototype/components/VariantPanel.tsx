import { useEffect, useRef, useState } from "react"
import { RefreshCw, X } from "lucide-react"
import { CHAR_IDS, CHARS, type CharId } from "../characters"
import { rasterCanvas } from "../paint"
import { type Raster } from "../raster"
import { usePrototype } from "../store"

export function VariantPanel() {
  const variants = usePrototype((state) => state.variants)
  const selected = usePrototype((state) => state.selectedVariant)
  const selectVariant = usePrototype((state) => state.selectVariant)
  const setPreviewIndex = usePrototype((state) => state.setPreviewIndex)
  const busy = usePrototype((state) => state.busy)
  const source = usePrototype((state) => state.variantSource)
  const mode = usePrototype((state) => state.mode)
  const image = usePrototype((state) => state.image)
  const generateFull = usePrototype((state) => state.generateFull)
  const generateRegion = usePrototype((state) => state.generateRegion)
  const cancelGenerate = usePrototype((state) => state.cancelGenerate)
  const generateKind = usePrototype((state) => state.generateKind)
  const generateFailed = usePrototype((state) => state.generateFailed)
  const assetId = usePrototype((state) => state.assetId)
  const selectAsset = usePrototype((state) => state.selectAsset)
  const fresh = usePrototype((state) => state.freshVariants)
  const variantCrop = usePrototype((state) => state.variantCrop)
  const [elapsed, setElapsed] = useState(0)

  useEffect(() => {
    if (!busy) {
      setElapsed(0)
      return
    }
    const started = Date.now()
    const timer = window.setInterval(() => setElapsed(Math.floor((Date.now() - started) / 1000)), 1000)
    return () => window.clearInterval(timer)
  }, [busy])

  useEffect(() => {
    if (!fresh) return
    const reduce = window.matchMedia("(prefers-reduced-motion: reduce)").matches
    if (reduce) return
    const timer = window.setTimeout(() => usePrototype.setState({ freshVariants: false }), 600)
    return () => window.clearTimeout(timer)
  }, [fresh])

  const crop = source === "region" ? variantCrop : null
  const tiles = busy ? [0, 1, 2] : variants.map((_, index) => index)
  const head = !source && !busy ? "결과" : source === "region" || generateKind === "region" ? "이 부분만 다시 만든 결과" : "전체를 다시 만든 결과"

  return (
    <aside className="variants" aria-label="결과">
      <section className="panel-sec">
        <p className="section-label">샘플</p>
        <div className="samples">
          {CHAR_IDS.map((id) => (
            <button
              key={id}
              type="button"
              className="sample"
              aria-pressed={assetId === id}
              aria-label={CHARS[id].label}
              disabled={busy}
              onClick={() => void selectAsset(id)}
            >
              <SampleThumb id={id} />
              <span>{CHARS[id].label}</span>
            </button>
          ))}
        </div>
      </section>
      <section className="panel-sec results">
        <p className="section-label">{head}</p>
        {!busy && variants.length === 0 ? (
          <p className="empty">
            {mode === "B"
              ? "그림에서 고칠 부위를 칠하고 이 부분만 다시 만들기를 누르면, 그 부위만 바꾼 결과 3개가 여기에 나옵니다."
              : "전체 다시 만들기를 누르면 새 결과 3개가 여기에 나옵니다."}
          </p>
        ) : (
          <div className="variant-list">
            {tiles.map((index) =>
              busy ? (
                <div key={index} className="variant skeleton" aria-hidden="true">
                  <span className="sk1" />
                  <span className="sk2" />
                </div>
              ) : (
                <button
                  key={index}
                  type="button"
                  className={fresh ? "variant fresh" : "variant"}
                  disabled={busy}
                  aria-pressed={selected === index}
                  aria-label={`결과 ${index + 1} (키 ${index + 1})`}
                  onClick={() => selectVariant(index)}
                  onMouseEnter={() => setPreviewIndex(index)}
                  onMouseLeave={() => setPreviewIndex(null)}
                  onFocus={() => setPreviewIndex(index)}
                  onBlur={() => setPreviewIndex(null)}
                >
                  <VariantThumb raster={variants[index].image} crop={crop} />
                  <span className="vt">
                    <em>결과 {index + 1}</em>
                    <strong>{variants[index].label}</strong>
                    <small>{variants[index].sub}</small>
                  </span>
                  <span className="apply">{selected === index ? "적용됨" : "적용"}</span>
                </button>
              ),
            )}
          </div>
        )}
        {busy && elapsed >= 1 ? <p className="hint">{elapsed}초</p> : null}
        {busy && elapsed >= 10 ? <p className="hint">오래 걸리고 있습니다. 기다리거나 취소할 수 있습니다.</p> : null}
        {generateFailed ? (
          <button type="button" onClick={() => void (source === "region" ? generateRegion() : generateFull())}>
            다시 시도
          </button>
        ) : null}
        {variants.length > 0 && !busy ? (
          <p className="tip-line">
            {selected != null
              ? "다른 결과를 누르면 그 결과로 바뀝니다. 처음으로 돌아가려면 되돌리기를 누르세요."
              : "올리면 그림에 미리 보이고, 누르면 적용합니다."}
          </p>
        ) : null}
      </section>
      <section className="panel-foot">
        {busy && generateKind === "full" ? (
          <button type="button" className="generate primary" onClick={cancelGenerate}>
            <X size={16} aria-hidden="true" /> 취소 (Esc)
          </button>
        ) : (
          <button type="button" className="generate" disabled={busy || !image} onClick={() => void generateFull()}>
            <RefreshCw size={18} aria-hidden="true" />
            전체 다시 만들기
          </button>
        )}
        <p className="note">
          원화 3장은 AI 이미지 생성 모델로 미리 만들었습니다. 이 화면은 칠한 부위의 색과 빛, 배경 효과만 바꾸는 모의 생성이며, 칠한 곳 밖의 픽셀은 바뀌지 않습니다.
        </p>
      </section>
    </aside>
  )
}

function SampleThumb({ id }: { id: CharId }) {
  return <img src={`${import.meta.env.BASE_URL}prototype/${id}.webp`} alt="" width={72} height={72} />
}

function VariantThumb({ raster, crop }: { raster: Raster; crop: [number, number, number] | null }) {
  const ref = useRef<HTMLCanvasElement>(null)
  useEffect(() => {
    const canvas = ref.current
    if (!canvas) return
    const context = canvas.getContext("2d")
    if (!context) return
    context.clearRect(0, 0, canvas.width, canvas.height)
    if (crop) {
      const [x, y, side] = crop
      context.drawImage(rasterCanvas(raster), x, y, side, side, 0, 0, canvas.width, canvas.height)
    } else {
      context.drawImage(rasterCanvas(raster), 0, 0, canvas.width, canvas.height)
    }
  }, [raster, crop])
  return <canvas ref={ref} width={104} height={104} />
}
