import { field, lead } from "../blocks"
import { GapBars } from "../charts/GapBars"
import { Filled, Md, useFill } from "../components/Md"
import { useData } from "../data"
import { FieldBlock, Figure, PillButton, siteUrls } from "../ui/Bits"
import { Band, Block, SectionHead, Sheet } from "../ui/Chrome"
import { SmartLink } from "../ui/SmartLink"
import { ArrowRight, ArrowUpRight } from "lucide-react"

const CARDS = [
  { id: "card_01", href: siteUrls.surveyUrl },
  { id: "card_02", href: siteUrls.colabUrl },
  { id: "card_03", href: siteUrls.driveUrl },
  { id: "card_04", href: "/prototype" },
] as const

const MORE = [
  { href: "/role", title: "지원 직무" },
  { href: "/analysis", title: "분석" },
  { href: "/design", title: "기능과 검증" },
  { href: "/method", title: "자료와 방법" },
] as const

function DetailLink({ href, children }: { href: string; children: string }) {
  return (
    <SmartLink className="detail-link" href={href}>
      {children}
      <ArrowRight size={16} aria-hidden="true" />
    </SmartLink>
  )
}

export function CaseStudy() {
  const data = useData()
  const fill = useFill()
  const steps = fill(field("prototype", "단계"))
    .split("\n")
    .map((line) => line.trim())
    .filter((line) => /^\d+\./.test(line))
    .map((line) => {
      const body = line.replace(/^\d+\.\s*/, "")
      const [title, ...rest] = body.split(" · ")
      return { no: line.match(/^\d+/)?.[0] ?? "", title, body: rest.join(", ") }
    })

  return (
    <>
      <section id="top" className="band dark">
        <Sheet className="hero-inner">
          <Block id="hero">
            <div className="hero-grid">
              <div>
                <p className="hero-eyebrow">
                  <Filled text={field("hero", "머리")} />
                </p>
                <h1 className="hero-title" tabIndex={-1}>
                  {fill(field("hero", "제목"))}
                </h1>
                <Md text={field("hero", "질문")} className="hero-question" />
                <Md text={field("hero", "한 줄")} className="hero-lead" />
                <div className="hero-actions">
                  <PillButton href="/prototype">시제품 써 보기</PillButton>
                  <PillButton href="/analysis" variant="secondary">
                    분석 보기
                  </PillButton>
                </div>
              </div>
              <figure className="hero-figure">
                <img
                  className="hero-shot"
                  src="/data/screens/hero_workspace.png"
                  alt="부분 재생성 시제품: 기사 원화에서 칠한 머리만 다시 만든 화면"
                  width={2432}
                  height={1184}
                  loading="eager"
                  fetchPriority="high"
                />
                <figcaption className="caption">
                  <Filled text={field("case_hero", "그림 설명")} />
                </figcaption>
              </figure>
            </div>
            <Md text={field("hero", "표시")} className="hero-foot muted" />
            <Md text={field("hero", "경고")} className="hero-foot soft" />
          </Block>
        </Sheet>
      </section>

      <Band id="problem" tone="light">
        <Sheet>
          <SectionHead en="Problem" ko="문제" statement={field("case_problem", "제목")} desc={<Md text={field("summary_why", "본문")} />} />
          <p className="caption">
            <Filled text={field("case_problem", "지원")} /> <DetailLink href="/role">지원 직무 자세히 보기</DetailLink>
          </p>
        </Sheet>
      </Band>

      <Band id="finding" tone="light">
        <Sheet>
          <SectionHead en="Finding" ko="발견" statement={field("findings", "한 줄")} desc={<Md text={field("summary_gap", "설명")} />} />
          <div className="grid-4-8 finding-split">
            <div className="finding-cards">
              {(["card_1", "card_2", "card_3"] as const).map((id) => (
                <Block key={id} id={id} className="finding-card">
                  <p className="summary-kicker">
                    <Filled text={field(id, "머리")} />
                  </p>
                  <h3>
                    <Filled text={field(id, "제목")} />
                  </h3>
                  <Md text={field(id, "본문")} />
                </Block>
              ))}
            </div>
            <Figure title={field("summary_gap", "제목")} caption="{{n_clean}}명, 대응표본 t, Holm 보정" kind="synthetic">
              <GapBars items={data.results.h1} names={data.names} candidates={data.results.candidate} limit={5} showCi={false} />
            </Figure>
          </div>
          <p>
            <DetailLink href="/analysis">분석 자세히 보기</DetailLink>
          </p>
        </Sheet>
      </Band>

      <Band id="solution" tone="dark">
        <Sheet>
          <SectionHead en="Solution" ko="제안" statement={field("summary_head", "제목")} desc={<Md text={field("summary_head", "본문")} />} />
          <Md text={field("summary_conclusion", "본문")} />
          <div className="grid-6-6 equal-boxes">
            <div className="dark-box">
              <FieldBlock label="개선할 경험" text={field("summary_conclusion", "개선할 경험")} />
            </div>
            <div className="dark-box">
              <FieldBlock label="보존할 경험" text={field("summary_conclusion", "보존할 경험")} />
            </div>
          </div>
          <p>
            <DetailLink href="/design#feature">기능 제안 자세히 보기</DetailLink>
          </p>
        </Sheet>
      </Band>

      <Band id="case-prototype" tone="light">
        <Sheet>
          <SectionHead en="Prototype" ko="시제품" statement={field("prototype", "한 줄")} desc={<Md text={field("case_prototype", "본문")} />} />
          <div className="cols-4 step-grid">
            {steps.map((step) => (
              <div key={step.no} className="step">
                <p className="step-no">{step.no}</p>
                <h3>{step.title}</h3>
                <p>{step.body}</p>
              </div>
            ))}
          </div>
          <div className="hero-actions case-actions">
            <PillButton href="/prototype">시제품 써 보기</PillButton>
            <DetailLink href="/design#prototype">만든 방법 자세히 보기</DetailLink>
          </div>
        </Sheet>
      </Band>

      <Band id="case-validation" tone="dark">
        <Sheet>
          <SectionHead en="Validation" ko="검증 계획" statement={field("validation", "한 줄")} desc={<Md text={field("validation", "본문")} />} />
          <div className="grid-6-6">
            {(["1단계", "2단계"] as const).map((name, index) => (
              <div key={name} className="step">
                <p className="phase-no">{index + 1}</p>
                <p>{fill(field("validation", name)).split(" · ")[0]}</p>
                <p className="card-body">{fill(field("validation", name)).split(" · ").slice(1).join(", ")}</p>
              </div>
            ))}
          </div>
          <p className="case-metric">
            <strong>{fill(field("validation", "지표 1")).split(" · ")[0]}</strong>
            {" "}
            {fill(field("validation", "지표 1")).split(" · ").slice(1).join(", ")}
          </p>
          <Md text={field("case_validation", "표본")} className="caption" />
          <p>
            <DetailLink href="/design#validation">검증 계획 자세히 보기</DetailLink>
          </p>
        </Sheet>
      </Band>

      <Band id="case-role" tone="light">
        <Sheet>
          <SectionHead en="My role" ko="내가 한 일" statement={field("case_role", "제목")} desc={<Md text={field("case_role", "본문")} />} />
          <div className="cols-4">
            {CARDS.map((card) => {
              const inner = (
                <>
                  <h3 className="output-head">
                    <Filled text={field(card.id, "머리")} />
                  </h3>
                  <p className="metric">
                    <Filled text={field(card.id, "수치")} />
                  </p>
                  <p className="card-body">
                    <Filled text={field(card.id, "무엇")} />
                  </p>
                  <p className="card-linktext">
                    <span className="card-link-label">
                      {card.href ? <Filled text={field(card.id, "링크")} /> : "준비 중"}
                      {card.href.startsWith("http") ? (
                        <>
                          <ArrowUpRight size={14} aria-hidden="true" />
                          <span className="visually-hidden">(새 창)</span>
                        </>
                      ) : card.href.startsWith("/") ? (
                        <ArrowRight size={16} aria-hidden="true" />
                      ) : null}
                    </span>
                  </p>
                </>
              )
              return card.href ? (
                <SmartLink key={card.id} id={card.id} className="output-card" href={card.href}>
                  {inner}
                </SmartLink>
              ) : (
                <div key={card.id} id={card.id} className="output-card">
                  {inner}
                </div>
              )
            })}
          </div>
          <p id="card_note" className="caption">
            <Filled text={lead("card_note")} />
          </p>
        </Sheet>
      </Band>

      <section id="more" className="band more-band">
        <Sheet>
          <SectionHead en="More" ko="더 보기" />
          <div className="grid-6-6 more-grid">
            {MORE.map((item) => (
              <SmartLink key={item.href} className="more-card" href={item.href}>
                <span className="more-title">{item.title}</span>
                <span className="more-detail">{fill(field("more", item.title))}</span>
                <ArrowRight size={20} aria-hidden="true" />
              </SmartLink>
            ))}
          </div>
        </Sheet>
      </section>
    </>
  )
}
