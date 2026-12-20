import Ajv from "ajv/dist/2020"
import schema from "../../../05_프로토타입/events.schema.json"

export const APP_VERSION = "0.1.0"

export const ALLOWED_KEYS = [
  "event",
  "ts",
  "user_id",
  "team_id",
  "group",
  "session_id",
  "app_version",
  "asset_id",
  "success",
  "latency_ms",
  "n_variants",
  "kind",
  "variant_index",
  "source",
  "mask_ratio",
  "dx",
  "dy",
  "scale",
  "depth",
  "width",
  "height",
] as const

const ajv = new Ajv({ allErrors: true, strict: false })
const validate = ajv.compile(schema)

type Common = {
  ts: string
  user_id: string
  team_id: string
  group: "A" | "B"
  session_id: string
  app_version: string
}

export type PrototypeEvent =
  | (Common & { event: "session_start"; asset_id: string | null })
  | (Common & {
      event: "asset_generate"
      success: boolean
      latency_ms: number
      n_variants: number
      kind: "full"
    })
  | (Common & { event: "variant_select"; variant_index: number; source: "full" | "region" })
  | (Common & { event: "region_regenerate"; success: boolean; latency_ms: number; mask_ratio: number })
  | (Common & { event: "canvas_transform"; kind: "move" | "scale"; dx: number; dy: number; scale: number })
  | (Common & { event: "undo" | "redo"; depth: number })
  | (Common & { event: "asset_export"; width: number; height: number })

type WithoutCommon<T> = T extends unknown ? Omit<T, keyof Common> : never
export type EventFields = WithoutCommon<PrototypeEvent>

export type EventContext = {
  user_id: string
  team_id: string
  group: "A" | "B"
  session_id: string
}

export function eventValid(event: unknown): boolean {
  return validate(event) === true
}

export function eventErrors(): string {
  return ajv.errorsText(validate.errors)
}

function random8(): string {
  const alphabet = "abcdefghijklmnopqrstuvwxyz0123456789"
  const bytes = new Uint8Array(8)
  if (globalThis.crypto?.getRandomValues) globalThis.crypto.getRandomValues(bytes)
  else {
    for (let index = 0; index < bytes.length; index += 1) bytes[index] = Math.floor(Math.random() * 256)
  }
  let out = ""
  for (const value of bytes) out += alphabet[value % alphabet.length]
  return out
}

export function createIdentity(): { user_id: string; team_id: string } {
  const fresh = () => ({ user_id: `u_${random8()}`, team_id: "t_demo" })
  try {
    const saved = sessionStorage.getItem("prototype_identity")
    if (saved) {
      const parsed = JSON.parse(saved) as { user_id?: string; team_id?: string }
      if (parsed.user_id && parsed.team_id) return { user_id: parsed.user_id, team_id: parsed.team_id }
    }
  } catch {
    /* 저장소를 못 열어도 새 가짜 아이디로 동작한다. */
  }
  const created = fresh()
  try {
    sessionStorage.setItem("prototype_identity", JSON.stringify(created))
  } catch {
    /* 저장 실패는 무시한다. */
  }
  return created
}

export function newSessionId(): string {
  return `s_${random8()}`
}

export function buildEvent(context: EventContext, fields: EventFields): PrototypeEvent {
  const event = {
    ...context,
    app_version: APP_VERSION,
    ts: new Date().toISOString(),
    ...fields,
  } as PrototypeEvent
  if (import.meta.env.DEV && !eventValid(event)) {
    console.error("이벤트 형식 오류", eventErrors(), event)
  }
  return event
}

export function eventSummary(event: PrototypeEvent): string {
  switch (event.event) {
    case "session_start":
      return `asset=${event.asset_id ?? "없음"}`
    case "asset_generate":
      return `success=${event.success} ${event.latency_ms}ms n=${event.n_variants}`
    case "variant_select":
      return `#${event.variant_index + 1} ${event.source}`
    case "region_regenerate":
      return `success=${event.success} mask=${event.mask_ratio} ${event.latency_ms}ms`
    case "canvas_transform":
      return `${event.kind} dx=${event.dx} dy=${event.dy} scale=${event.scale}`
    case "undo":
    case "redo":
      return `depth=${event.depth}`
    case "asset_export":
      return `${event.width}×${event.height}`
    default:
      return ""
  }
}
