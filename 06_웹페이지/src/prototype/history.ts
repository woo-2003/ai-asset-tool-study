export type History<T> = {
  current: T
  commit: (next: T) => void
  undo: () => boolean
  redo: () => boolean
  canUndo: () => boolean
  canRedo: () => boolean
  depth: () => number
}

/** 최대 `limit`단계만 남긴다. 그보다 오래된 상태는 버린다. */
export function createHistory<T>(initial: T, limit = 20): History<T> {
  let current = initial
  const past: T[] = []
  const future: T[] = []
  return {
    get current() {
      return current
    },
    commit(next: T) {
      past.push(current)
      if (past.length > limit) past.shift()
      current = next
      future.length = 0
    },
    undo() {
      const previous = past.pop()
      if (previous === undefined) return false
      future.push(current)
      current = previous
      return true
    },
    redo() {
      const next = future.pop()
      if (next === undefined) return false
      past.push(current)
      if (past.length > limit) past.shift()
      current = next
      return true
    },
    canUndo() {
      return past.length > 0
    },
    canRedo() {
      return future.length > 0
    },
    depth() {
      return past.length
    },
  }
}
