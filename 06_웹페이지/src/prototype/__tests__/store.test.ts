import { beforeEach, describe, expect, it } from "vitest"
import { resetPrototype, usePrototype } from "../store"
import { installTestLoaders } from "./testLoaders"

async function readyKnight() {
  installTestLoaders()
  resetPrototype()
  const store = usePrototype.getState()
  store.boot()
  await store.whenReady()
}

describe("부분 재생성", () => {
  beforeEach(() => {
    installTestLoaders()
  })

  it("칠한 곳 밖 픽셀은 바뀌지 않고 변형은 3개다", async () => {
    await readyKnight()
    const store = usePrototype.getState()
    const before = usePrototype.getState().image
    expect(before).toBeTruthy()
    store.beginStroke()
    store.dab(260, 260)
    store.endStroke()
    expect(usePrototype.getState().part).toBe("hair")
    await store.generateRegion({ delayMs: 0 })
    const after = usePrototype.getState()
    expect(after.variants).toHaveLength(3)
    const mask = after.mask
    for (const variant of after.variants) {
      let mismatch = -1
      for (let pixel = 0; pixel < mask.length; pixel += 1) {
        if (mask[pixel] !== 0) continue
        const offset = pixel * 4
        if (
          variant.image.data[offset] !== before!.data[offset]
          || variant.image.data[offset + 1] !== before!.data[offset + 1]
          || variant.image.data[offset + 2] !== before!.data[offset + 2]
          || variant.image.data[offset + 3] !== before!.data[offset + 3]
        ) {
          mismatch = pixel
          break
        }
      }
      expect(mismatch).toBe(-1)
    }
  })

  it("전체 다시 만들기는 변형 3개를 만든다", async () => {
    await readyKnight()
    await usePrototype.getState().generateFull({ delayMs: 0 })
    expect(usePrototype.getState().variants).toHaveLength(3)
  })

  it("부분 결과를 적용한 뒤에도 작은 그림 자리와 적용 번호가 남는다", async () => {
    await readyKnight()
    const store = usePrototype.getState()
    store.beginStroke()
    store.dab(260, 260)
    store.endStroke()
    await store.generateRegion({ delayMs: 0 })
    const crop = usePrototype.getState().variantCrop
    expect(crop).toBeTruthy()
    store.selectVariant(1)
    const after = usePrototype.getState()
    expect(after.variantCrop).toEqual(crop)
    expect(after.selectedVariant).toBe(1)
    expect(after.hasMask).toBe(false)
  })
})
