import { useState } from "react"
import { List, X } from "lucide-react"
import { eventSummary } from "../events"
import { usePrototype } from "../store"

export function LogPanel() {
  const [open, setOpen] = useState(false)
  const events = usePrototype((state) => state.events)
  const clearLog = usePrototype((state) => state.clearLog)
  const failSimulate = usePrototype((state) => state.failSimulate)
  const setFailSimulate = usePrototype((state) => state.setFailSimulate)
  const [confirm, setConfirm] = useState(false)
  const waitPreset = usePrototype((state) => state.waitPreset)
  const setWaitPreset = usePrototype((state) => state.setWaitPreset)
  const recent = events.slice(-12).reverse()

  return (
    <section className={open ? "log open" : "log"} aria-label="행동 기록">
      <button type="button" className="logbtn" aria-expanded={open} onClick={() => setOpen((value) => !value)}>
        <List size={18} aria-hidden="true" />
        행동 기록 {events.length}
      </button>
      {open ? (
        <div className="drawer">
          <header>
            <h3>행동 기록</h3>
            <button type="button" className="icon-btn" aria-label="닫기" onClick={() => setOpen(false)}>
              <X size={18} aria-hidden="true" />
            </button>
          </header>
          <div className="log-table-wrap">
            <table>
              <thead>
                <tr>
                  <th>시각</th>
                  <th>이벤트</th>
                  <th>주요 필드</th>
                </tr>
              </thead>
              <tbody>
                {recent.map((event, index) => (
                  <tr key={`${event.ts}-${index}`}>
                    <td>{event.ts.slice(11, 23)}</td>
                    <td>{event.event}</td>
                    <td>{eventSummary(event)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <div className="log-bar">
            <label className="fail-toggle">
              <input type="checkbox" checked={failSimulate} onChange={(event) => setFailSimulate(event.target.checked)} />
              실패 시험
            </label>
            <label className="fail-toggle">
              대기 시간
              <select aria-label="대기 시간" value={waitPreset} onChange={(event) => setWaitPreset(event.target.value as "normal" | "5" | "15")}>
                <option value="normal">보통(0.6~1.2초)</option>
                <option value="5">5초</option>
                <option value="15">15초</option>
              </select>
            </label>
            <button type="button" onClick={() => download(events)}>
              JSON 내려받기
            </button>
            {confirm ? (
              <span>
                기록 {events.length}건을 지울까요?{" "}
                <button
                  type="button"
                  onClick={() => {
                    clearLog()
                    setConfirm(false)
                  }}
                >
                  지우기
                </button>{" "}
                <button type="button" onClick={() => setConfirm(false)}>
                  취소
                </button>
              </span>
            ) : (
              <button type="button" onClick={() => setConfirm(true)}>
                지우기
              </button>
            )}
            <span className="log-note">기록은 이 탭을 닫을 때까지 남습니다. 새로고침해도 유지됩니다.</span>
          </div>
        </div>
      ) : null}
    </section>
  )
}

function download(events: ReturnType<typeof usePrototype.getState>["events"]): void {
  const body = events.map((event) => JSON.stringify(event)).join("\n")
  const blob = new Blob([body ? `${body}\n` : ""], { type: "application/jsonl" })
  const link = document.createElement("a")
  link.href = URL.createObjectURL(blob)
  link.download = "session.jsonl"
  link.click()
  URL.revokeObjectURL(link.href)
}
