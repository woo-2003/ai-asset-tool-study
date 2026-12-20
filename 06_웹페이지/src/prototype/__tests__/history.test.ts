import { describe, expect, it } from "vitest"
import { createHistory } from "../history"

describe("되돌리기", () => {
  it("20단계까지만 되돌리고, 새 조작을 하면 다시하기가 비워진다", () => {
    const history = createHistory(0, 20)
    for (let step = 1; step <= 25; step += 1) history.commit(step)
    expect(history.current).toBe(25)

    let undone = 0
    while (history.undo()) undone += 1
    expect(undone).toBe(20)
    expect(history.undo()).toBe(false)
    expect(history.current).toBe(5)

    expect(history.redo()).toBe(true)
    expect(history.current).toBe(6)
    history.commit(100)
    expect(history.redo()).toBe(false)
    expect(history.current).toBe(100)
  })

  it("canUndo와 canRedo가 commit·undo·redo 뒤에 맞게 바뀐다", () => {
    const history = createHistory(0)
    expect(history.canUndo()).toBe(false)
    expect(history.canRedo()).toBe(false)
    history.commit(1)
    expect(history.canUndo()).toBe(true)
    expect(history.canRedo()).toBe(false)
    history.undo()
    expect(history.canUndo()).toBe(false)
    expect(history.canRedo()).toBe(true)
    history.redo()
    expect(history.canUndo()).toBe(true)
    expect(history.canRedo()).toBe(false)
  })
})
