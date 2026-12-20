import { beforeEach, describe, expect, it } from "vitest"
import { assetFileName } from "../paint"
import { WORK_SIZE } from "../raster"
import { resetPrototype, usePrototype } from "../store"
import { installTestLoaders } from "./testLoaders"

describe("브러시", () => {
  beforeEach(() => {
    installTestLoaders()
  })

  it("떨어진 두 점을 선으로 잇고 한 획은 되돌리기 한 단계다", async () => {
    resetPrototype()
    const store = usePrototype.getState()
    store.boot()
    await store.whenReady()
    await store.selectAsset("knight")
    store.setBrushSize(24)
    const depth = usePrototype.getState().history?.depth() ?? -1
    store.beginStroke()
    store.dab(10, 10)
    store.dab(200, 10)
    store.endStroke()
    const mask = usePrototype.getState().mask
    let covered = true
    for (let x = 10; x <= 200; x += 1) {
      if (mask[10 * WORK_SIZE + x] === 0) covered = false
    }
    expect(covered).toBe(true)
    expect(usePrototype.getState().history?.depth()).toBe(depth + 1)
    store.undo()
    expect(usePrototype.getState().history?.depth()).toBe(depth)
  })
})

describe("내보내기 파일 이름", () => {
  it("브라우저 지역 시각으로 만든다", () => {
    expect(assetFileName(new Date(2026, 11, 1, 2, 29, 46))).toBe("asset_20261201_022946.png")
  })
})
