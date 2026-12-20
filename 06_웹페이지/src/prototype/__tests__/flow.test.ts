import { beforeEach, describe, expect, it } from "vitest"
import { ALLOWED_KEYS, eventValid } from "../events"
import { resetPrototype, usePrototype } from "../store"
import { installTestLoaders } from "./testLoaders"

async function ready() {
  installTestLoaders()
  resetPrototype()
  const store = usePrototype.getState()
  store.boot()
  await store.whenReady()
}

describe("이벤트", () => {
  beforeEach(() => {
    installTestLoaders()
  })

  it("흐름 1~7의 이벤트가 순서대로 있고 스키마를 통과한다", async () => {
    await ready()
    const store = usePrototype.getState()
    await store.selectAsset("knight")
    await store.generateFull({ delayMs: 0 })
    store.selectVariant(0)
    store.beginStroke()
    store.dab(260, 260)
    store.endStroke()
    await store.generateRegion({ delayMs: 0 })
    store.selectVariant(1)
    store.nudge(4, -2)
    store.commitTransform({ kind: "move", dx: 4, dy: -2, scale: 1 })
    store.scaleBy(1.1)
    store.commitTransform({ kind: "scale", dx: 0, dy: 0, scale: 1.1 })
    store.undo()
    store.redo()
    store.markExported()

    const events = usePrototype.getState().events
    expect(events.map((event) => event.event)).toEqual([
      "session_start",
      "asset_generate",
      "variant_select",
      "region_regenerate",
      "variant_select",
      "canvas_transform",
      "canvas_transform",
      "undo",
      "redo",
      "asset_export",
    ])
    for (const event of events) {
      expect(eventValid(event), JSON.stringify(event)).toBe(true)
      for (const key of Object.keys(event)) {
        expect(ALLOWED_KEYS).toContain(key)
      }
    }
    const region = events.find((event) => event.event === "region_regenerate")
    const full = events.find((event) => event.event === "variant_select" && event.source === "full")
    const part = events.find((event) => event.event === "variant_select" && event.source === "region")
    expect(full).toBeTruthy()
    expect(part).toBeTruthy()
    expect(region && region.event === "region_regenerate" && region.mask_ratio).toBeGreaterThan(0)
    const exported = events.find((event) => event.event === "asset_export")
    expect(exported && exported.event === "asset_export" && exported.width).toBe(1024)
    expect(exported && exported.event === "asset_export" && exported.height).toBe(1024)
  })
})
