import { useEffect, useState } from "react"
import { ArrowUp } from "lucide-react"

export function BackToTop() {
  const [show, setShow] = useState(false)

  useEffect(() => {
    const onScroll = () => setShow(window.scrollY > window.innerHeight * 2)
    onScroll()
    window.addEventListener("scroll", onScroll, { passive: true })
    return () => window.removeEventListener("scroll", onScroll)
  }, [])

  if (!show) return null

  return (
    <button
      type="button"
      className="back-top"
      aria-label="맨 위로"
      onClick={() => {
        const reduce = window.matchMedia("(prefers-reduced-motion: reduce)").matches
        window.scrollTo({ top: 0, behavior: reduce ? "auto" : "smooth" })
        const heading = document.querySelector("main h1")
        if (heading instanceof HTMLElement) {
          heading.tabIndex = -1
          heading.focus({ preventScroll: true })
        }
      }}
    >
      <ArrowUp size={20} aria-hidden="true" />
    </button>
  )
}
