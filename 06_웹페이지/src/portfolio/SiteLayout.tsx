import { useEffect } from "react"
import { Outlet, useLocation, useNavigate, useNavigationType } from "react-router-dom"
import { contentCards, USED_BLOCKS } from "./blocks"
import { useCardCheck } from "./cards"
import { DataProvider, useData } from "./data"
import type { PortfolioData } from "./data"
import { legacyTarget } from "./routes"
import { Footer, SiteHeader } from "./sections/Home"
import { BackToTop } from "./ui/BackToTop"

let spaNav = false
let smoothHash = false
let stopHold: (() => void) | null = null
let pendingRestore: number | null = null
let restoreReady = false
let restoreGen = 0

export function markSmoothHash() {
  smoothHash = true
}

function openDetails(node: HTMLElement) {
  let parent: HTMLElement | null = node.parentElement
  while (parent) {
    if (parent instanceof HTMLDetailsElement) parent.open = true
    parent = parent.parentElement
  }
}

function scrollInstant(top: number) {
  window.scrollTo({ top, left: 0, behavior: "instant" })
}

function holdPosition(apply: () => void) {
  stopHold?.()
  apply()
  let stopped = false
  const observer = new ResizeObserver(() => {
    if (!stopped) apply()
  })
  const stop = () => {
    if (stopped) return
    stopped = true
    observer.disconnect()
    window.clearTimeout(timer)
    window.removeEventListener("wheel", stop)
    window.removeEventListener("touchstart", stop)
    window.removeEventListener("keydown", onKey)
    if (stopHold === stop) stopHold = null
  }
  const onKey = (event: KeyboardEvent) => {
    if (["ArrowUp", "ArrowDown", "PageUp", "PageDown", "Home", "End", " ", "Spacebar"].includes(event.key)) stop()
  }
  observer.observe(document.body)
  const timer = window.setTimeout(stop, 1500)
  window.addEventListener("wheel", stop, { passive: true })
  window.addEventListener("touchstart", stop, { passive: true })
  window.addEventListener("keydown", onKey)
  stopHold = stop
}

export function useScrollMemory() {
  useData()
  const location = useLocation()
  const navigate = useNavigate()
  const navType = useNavigationType()

  useEffect(() => {
    history.scrollRestoration = "manual"
    restoreReady = false
    pendingRestore = null
    const key = `scroll:${location.pathname}`
    const save = () => {
      if (!restoreReady) return
      const y = window.scrollY
      if (pendingRestore != null) {
        const target = pendingRestore
        if (Math.abs(y - target) <= 8) {
          sessionStorage.setItem(key, String(Math.round(target)))
          return
        }
        if (y <= 8 && target > 8) return
        pendingRestore = null
        stopHold?.()
      }
      sessionStorage.setItem(key, String(Math.round(y)))
    }
    const timer = window.setInterval(save, 200)
    window.addEventListener("scroll", save, { passive: true })
    window.addEventListener("pagehide", save)
    return () => {
      window.clearInterval(timer)
      window.removeEventListener("scroll", save)
      window.removeEventListener("pagehide", save)
    }
  }, [location.pathname])

  useEffect(() => {
    if (location.pathname === "/" && location.hash) {
      const id = decodeURIComponent(location.hash.slice(1))
      if (!document.getElementById(id)) {
        const next = legacyTarget(location.hash)
        if (next) {
          pendingRestore = null
          restoreReady = true
          navigate(next, { replace: true })
          return
        }
      }
    }
    const savedNow = navType === "POP" ? sessionStorage.getItem(`scroll:${location.pathname}`) : null
    restoreReady = false
    pendingRestore = savedNow != null ? Number(savedNow) : null
    let second = 0
    const first = requestAnimationFrame(() => {
      second = requestAnimationFrame(() => {
        const id = location.hash.slice(1)
        if (id) {
          const node = document.getElementById(id)
          if (node) openDetails(node)
        }
        const useSmooth = smoothHash
        smoothHash = false
        const beginRestore = (top: number) => {
          const gen = ++restoreGen
          pendingRestore = top
          restoreReady = true
          holdPosition(() => scrollInstant(top))
          window.setTimeout(() => {
            if (restoreGen === gen && pendingRestore === top) pendingRestore = null
          }, 1600)
        }
        if (navType === "POP" && spaNav && savedNow != null) {
          beginRestore(Number(savedNow))
          spaNav = true
          return
        }
        if (id) {
          const node = document.getElementById(id)
          if (node) {
            pendingRestore = null
            restoreReady = true
            if (useSmooth && !window.matchMedia("(prefers-reduced-motion: reduce)").matches) {
              node.scrollIntoView({ behavior: "smooth", block: "start" })
            } else {
              holdPosition(() => node.scrollIntoView({ behavior: "instant", block: "start" }))
            }
            spaNav = true
            return
          }
        }
        if (navType === "POP" && savedNow != null) {
          beginRestore(Number(savedNow))
          spaNav = true
          return
        }
        pendingRestore = null
        restoreReady = true
        spaNav = true
        holdPosition(() => scrollInstant(0))
        if (navType === "PUSH" && !location.hash) {
          const heading = document.querySelector("main h1")
          if (heading instanceof HTMLElement) {
            heading.tabIndex = -1
            heading.focus({ preventScroll: true })
          }
        }
      })
    })
    return () => {
      cancelAnimationFrame(first)
      cancelAnimationFrame(second)
    }
  }, [location.pathname, location.hash, navType, navigate])
}

function ScrollMemory() {
  useScrollMemory()
  return null
}

function Ready({ initial }: { initial: PortfolioData | null }) {
  useCardCheck(contentCards(), USED_BLOCKS)
  return (
    <DataProvider initial={initial}>
      <ScrollMemory />
      <Outlet />
    </DataProvider>
  )
}

export function SiteLayout({ initial = null }: { initial?: PortfolioData | null }) {
  return (
    <div className="portfolio">
      <SiteHeader />
      <main id="main" tabIndex={-1}>
        <Ready initial={initial} />
      </main>
      <Footer />
      <BackToTop />
    </div>
  )
}
