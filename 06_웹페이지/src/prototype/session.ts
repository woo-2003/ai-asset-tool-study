import type { CharId } from "./characters"
import type { PrototypeEvent } from "./events"

export const SESSION_KEY = "prototype_session_v1"

export type WaitPreset = "normal" | "5" | "15"

export type SavedSession = {
  mode: "A" | "B"
  assetId: CharId | string | null
  events: PrototypeEvent[]
  image: string | null
  x: number
  y: number
  scale: number
  failSimulate: boolean
  waitPreset: WaitPreset
}

export function serializeSession(saved: SavedSession): string {
  return JSON.stringify(saved)
}

export function parseSession(raw: string): SavedSession | null {
  try {
    const value = JSON.parse(raw) as SavedSession
    if (value.mode !== "A" && value.mode !== "B") return null
    if (!Array.isArray(value.events)) return null
    return value
  } catch {
    return null
  }
}

let warned = false

export function writeSession(storage: Pick<Storage, "setItem">, saved: SavedSession): void {
  try {
    storage.setItem(SESSION_KEY, serializeSession(saved))
  } catch {
    try {
      storage.setItem(SESSION_KEY, serializeSession({ ...saved, image: null }))
    } catch {
      if (!warned) {
        warned = true
        console.warn("시제품 작업을 저장하지 못했습니다.")
      }
    }
  }
}
