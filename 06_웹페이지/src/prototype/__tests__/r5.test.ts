import { beforeEach, describe, expect, it } from "vitest"
import { parseSession, serializeSession, writeSession, type SavedSession } from "../session"
import { resetPrototype, usePrototype } from "../store"
import { installTestLoaders } from "./testLoaders"

const saved: SavedSession = {
  mode: "B",
  assetId: "knight",
  events: [],
  image: null,
  x: 12,
  y: 8,
  scale: 1.2,
  failSimulate: false,
  waitPreset: "normal",
}

describe("시제품 대기와 저장", () => {
  beforeEach(() => {
    installTestLoaders()
  })

  it("boot 뒤 기사 원화가 올라가 있다", async () => {
    resetPrototype()
    usePrototype.getState().boot()
    await usePrototype.getState().whenReady()
    const state = usePrototype.getState()
    expect(state.assetId).toBe("knight")
    expect(state.image).toBeTruthy()
    expect(state.image?.width).toBe(1024)
  })

  it("취소를 하면 변형과 기록이 늘지 않는다", async () => {
    resetPrototype()
    const store = usePrototype.getState()
    store.boot()
    await store.whenReady()
    const beforeVariants = usePrototype.getState().variants.length
    const beforeEvents = usePrototype.getState().events.length
    const running = store.generateFull({ delayMs: 50 })
    store.cancelGenerate()
    await new Promise((resolve) => setTimeout(resolve, 80))
    await running
    const after = usePrototype.getState()
    expect(after.busy).toBe(false)
    expect(after.variants.length).toBe(beforeVariants)
    expect(after.events.length).toBe(beforeEvents)
  })

  it("그림을 뺀 저장본이 왕복하고, 저장 실패가 상태를 멈추지 않는다", () => {
    expect(parseSession(serializeSession(saved))).toEqual(saved)
    const throwing = {
      setItem() {
        throw new Error("quota")
      },
    }
    expect(() => writeSession(throwing, saved)).not.toThrow()
  })
})
