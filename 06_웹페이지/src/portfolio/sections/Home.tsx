import { useEffect, useState } from "react"
import { NavLink } from "react-router-dom"
import { field } from "../blocks"
import { loadPortfolioData } from "../data"
import { Block, Sheet } from "../ui/Chrome"
import { TextLink, siteUrls } from "../ui/Bits"
import { SmartLink } from "../ui/SmartLink"

const LINKS = [
  { to: "/", label: "사례 연구", end: true },
  { to: "/role", label: "지원 직무", end: false },
  { to: "/analysis", label: "분석", end: false },
  { to: "/design", label: "기능과 검증", end: false },
  { to: "/method", label: "자료와 방법", end: false },
] as const

export function SiteHeader() {
  const preload = () => {
    void import("../../prototype/PrototypePage")
  }
  return (
    <header className="site-header">
      <a className="skip-link" href="#main">본문으로 건너뛰기</a>
      <NavLink className="wordmark" to="/" end>WOOYOUNG JUNG</NavLink>
      <nav className="chapters" aria-label="페이지">
        {LINKS.map((link) => (
          <NavLink key={link.to} to={link.to} end={link.end}>
            {link.label}
          </NavLink>
        ))}
      </nav>
      <NavLink className="header-cta" to="/prototype" onMouseEnter={preload} onFocus={preload}>
        시제품 써 보기
      </NavLink>
    </header>
  )
}

export function Footer() {
  const [generated, setGenerated] = useState("")
  useEffect(() => {
    let alive = true
    loadPortfolioData()
      .then((data) => {
        if (alive) setGenerated(data.results.generated_at)
      })
      .catch(() => undefined)
    return () => {
      alive = false
    }
  }, [])
  return (
    <footer className="band dark site-footer">
      <Sheet>
        <Block id="footer">
          <SmartLink className="wordmark" href="/">WOOYOUNG JUNG</SmartLink>
          <p>{field("footer", "한 줄")}</p>
          <p className="caption">{field("footer", "작성")}</p>
          {generated ? <p className="caption">분석 결과 파일 생성 {generated}</p> : null}
          <p className="footer-links">
            <TextLink href={siteUrls.surveyUrl} label="설문" external />
            <TextLink href={siteUrls.colabUrl} label="Colab" external />
            <TextLink href={siteUrls.driveUrl} label="데이터 폴더" external />
            <TextLink href={siteUrls.repoUrl} label="코드" external />
            <TextLink href="/prototype" label="시제품" />
          </p>
        </Block>
      </Sheet>
    </footer>
  )
}
