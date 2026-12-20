import { useLayoutEffect, useRef, useState } from "react"

function isNarrow() {
  return typeof window !== "undefined" && typeof window.matchMedia === "function" && window.matchMedia("(max-width: 639px)").matches
}

export function useNarrowChart(fallback: number) {
  const ref = useRef<HTMLDivElement>(null)
  const [narrow, setNarrow] = useState(isNarrow)
  const [fitWidth, setFitWidth] = useState(fallback)

  useLayoutEffect(() => {
    const media = window.matchMedia("(max-width: 639px)")
    const sync = () => {
      setNarrow(media.matches)
      const box = ref.current
      if (box) setFitWidth(Math.max(240, Math.round(box.clientWidth)))
    }
    sync()
    media.addEventListener("change", sync)
    const observer = new ResizeObserver(sync)
    if (ref.current) observer.observe(ref.current)
    return () => {
      media.removeEventListener("change", sync)
      observer.disconnect()
    }
  }, [])

  return { ref, narrow, width: narrow ? fitWidth : fallback }
}
