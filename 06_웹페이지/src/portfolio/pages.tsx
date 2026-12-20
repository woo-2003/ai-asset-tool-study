import { useEffect, useRef, useState } from "react"
import { Link, useLocation, useNavigate } from "react-router-dom"
import { ArrowRight } from "lucide-react"
import { field } from "./blocks"
import { Md, useFill } from "./components/Md"
import { Correlations } from "./sections/Correlations"
import { Feature } from "./sections/Feature"
import { Findings } from "./sections/Findings"
import { CaseStudy } from "./sections/Case"
import { Kano } from "./sections/Kano"
import { Market } from "./sections/Market"
import { Method } from "./sections/Method"
import { Prototype } from "./sections/Prototype"
import { Role } from "./sections/Role"
import { Segments } from "./sections/Segments"
import { Sources } from "./sections/Sources"
import { Validation } from "./sections/Validation"
import { Voices } from "./sections/Voices"
import { SmartLink } from "./ui/SmartLink"
import { markSmoothHash } from "./SiteLayout"
import { Sheet } from "./ui/Chrome"

const HOME_TITLE = "정우영 | AI 생성 도구 부분 재생성 기획 포트폴리오"

const ROLE_LINKS = [
  { label: "지원 공고", id: "posting" },
  { label: "넥슨의 사업", id: "business" },
  { label: "AI 소식", id: "ai_news" },
  { label: "지원 동기", id: "motivation" },
  { label: "역량", id: "capabilities" },
  { label: "경험", id: "experience" },
]
const ANALYSIS_LINKS = [
  { label: "중요도와 만족도", id: "findings" },
  { label: "집단 비교", id: "segments" },
  { label: "새 기능의 종류", id: "kano" },
  { label: "점수 간 상관", id: "correlations" },
  { label: "서술형 의견", id: "voices" },
  { label: "공고와 기사", id: "market" },
]
const DESIGN_LINKS = [
  { label: "기능 제안", id: "feature" },
  { label: "시제품", id: "prototype" },
  { label: "검증 계획", id: "validation" },
]
const METHOD_LINKS = [
  { label: "자료와 방법", id: "method" },
  { label: "출처와 기록", id: "sources" },
]
const MORE = [
  { href: "/", title: "사례 연구", detail: "hero" },
  { href: "/role", title: "지원 직무", detail: "지원 직무" },
  { href: "/analysis", title: "분석", detail: "분석" },
  { href: "/design", title: "기능과 검증", detail: "기능과 검증" },
  { href: "/method", title: "자료와 방법", detail: "자료와 방법" },
] as const

function useTitle(title: string) {
  useEffect(() => {
    document.title = title
  }, [title])
}

function SubNav({ links }: { links: { label: string; id: string }[] }) {
  const location = useLocation()
  const navigate = useNavigate()
  const [current, setCurrent] = useState(links[0]?.id ?? "")
  const navRef = useRef<HTMLElement>(null)
  useEffect(() => {
    const nodes = links.map((link) => document.getElementById(link.id)).filter((node) => node !== null)
    const seen = new Map<string, number>()
    const observer = new IntersectionObserver(
      (entries) => {
        for (const entry of entries) {
          if (entry.isIntersecting) seen.set(entry.target.id, entry.intersectionRect.height)
          else seen.delete(entry.target.id)
        }
        const best = [...seen.entries()].sort((a, b) => b[1] - a[1])[0]
        if (best) setCurrent(best[0])
      },
      { rootMargin: "-20% 0px -60% 0px", threshold: [0, 0.25, 0.5] },
    )
    for (const node of nodes) observer.observe(node)
    return () => observer.disconnect()
  }, [links])
  useEffect(() => {
    const nav = navRef.current
    const link = nav?.querySelector('[aria-current="location"]')
    if (!(nav instanceof HTMLElement) || !(link instanceof HTMLElement)) return
    const navBox = nav.getBoundingClientRect()
    const linkBox = link.getBoundingClientRect()
    if (linkBox.left < navBox.left) nav.scrollLeft += linkBox.left - navBox.left
    else if (linkBox.right > navBox.right) nav.scrollLeft += linkBox.right - navBox.right
  }, [current])
  return (
    <nav ref={navRef} className="subnav" aria-label="이 페이지의 절">
      {links.map((link) => (
        <Link
          key={link.id}
          to={`${location.pathname}#${link.id}`}
          aria-current={current === link.id ? "location" : undefined}
          onClick={(event) => {
            if (event.metaKey || event.ctrlKey || event.shiftKey || event.altKey || event.button !== 0) return
            event.preventDefault()
            markSmoothHash()
            navigate(`${location.pathname}#${link.id}`)
          }}
        >
          {link.label}
        </Link>
      ))}
    </nav>
  )
}

function readingKeyOpen() {
  return typeof window === "undefined" || typeof window.matchMedia !== "function" || !window.matchMedia("(max-width: 639px)").matches
}

function ReadingKey() {
  const [open, setOpen] = useState(readingKeyOpen)

  useEffect(() => {
    const media = window.matchMedia("(max-width: 639px)")
    const sync = () => setOpen(!media.matches)
    sync()
    media.addEventListener("change", sync)
    return () => media.removeEventListener("change", sync)
  }, [])

  return (
    <details
      className="callout reading-key"
      open={open}
      onToggle={(event) => {
        const next = event.currentTarget.open
        if (readingKeyOpen() && next === false) {
          event.currentTarget.open = true
          setOpen(true)
          return
        }
        setOpen(next)
      }}
    >
      <summary className="block-title">
        {field("reading_key", "제목")}
        <span className="reading-key-mark" aria-hidden="true" />
      </summary>
      <Md text={field("reading_key", "본문")} />
    </details>
  )
}

function PageHead({ titleId, links, readingKey = false }: { titleId: string; links: { label: string; id: string }[]; readingKey?: boolean }) {
  const fill = useFill()
  const title = fill(field(titleId, "제목"))
  useTitle(`${title} | 정우영 포트폴리오`)
  return (
    <>
      <div className="page-head">
        <Sheet>
          <h1 tabIndex={-1}>{title}</h1>
          <p>{fill(field(titleId, "설명"))}</p>
          {readingKey ? <ReadingKey /> : null}
        </Sheet>
      </div>
      <SubNav links={links} />
    </>
  )
}

export function CasePage() {
  useTitle(HOME_TITLE)
  return <CaseStudy />
}

export function RolePage() {
  return (
    <>
      <PageHead titleId="page_role" links={ROLE_LINKS} />
      <Role />
    </>
  )
}

export function AnalysisPage() {
  return (
    <>
      <PageHead titleId="page_analysis" links={ANALYSIS_LINKS} readingKey />
      <Findings />
      <Segments />
      <Kano />
      <Correlations />
      <Voices />
      <Market />
    </>
  )
}

export function DesignPage() {
  return (
    <>
      <PageHead titleId="page_design" links={DESIGN_LINKS} readingKey />
      <Feature />
      <Prototype />
      <Validation />
    </>
  )
}

export function MethodPage() {
  return (
    <>
      <PageHead titleId="page_method" links={METHOD_LINKS} readingKey />
      <Method />
      <Sources />
    </>
  )
}

export function NotFoundPage() {
  const fill = useFill()
  const title = fill(field("not_found", "제목"))
  useTitle("없는 주소 | 정우영 포트폴리오")
  return (
    <div className="page-head">
      <Sheet>
        <h1 tabIndex={-1}>{title}</h1>
        <p>{fill(field("not_found", "설명"))}</p>
        <div className="more-grid">
          {MORE.map((item) => (
            <SmartLink key={item.href} className="more-card" href={item.href}>
              <span className="more-title">{item.title}</span>
              <span className="more-detail">{item.detail === "hero" ? fill(field("hero", "한 줄")) : fill(field("more", item.detail))}</span>
              <ArrowRight size={20} aria-hidden="true" />
            </SmartLink>
          ))}
        </div>
      </Sheet>
    </div>
  )
}
