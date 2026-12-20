import { useState } from "react"

const STEPS = [
  "1. 고칠 곳을 브러시로 칠합니다.",
  "2. 칠한 부위가 맞는지 확인하고, 틀리면 다른 부위로 바꿉니다.",
  "3. 이 부분만 다시 만들기를 누릅니다.",
  "4. 결과 하나를 고릅니다.",
]

function seenHelp(): boolean {
  try {
    return localStorage.getItem("prototype_help_seen") === "1"
  } catch {
    return false
  }
}

function markHelp(): void {
  try {
    localStorage.setItem("prototype_help_seen", "1")
  } catch {
    /* 저장에 실패해도 안내는 닫힌다. */
  }
}

export function HelpOverlay() {
  const [open, setOpen] = useState(() => !seenHelp())
  if (!open) return null
  return (
    <aside className="help-card">
      <p className="section-label">처음 안내</p>
      <ol>
        {STEPS.map((step) => (
          <li key={step}>{step}</li>
        ))}
      </ol>
      <button
        type="button"
        onClick={() => {
          markHelp()
          setOpen(false)
        }}
      >
        안내 닫기
      </button>
    </aside>
  )
}
