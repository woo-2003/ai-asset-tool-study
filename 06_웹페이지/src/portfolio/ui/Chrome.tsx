import type { ReactNode } from "react"
import { SECTION_IDS } from "../blocks"
import { useFill } from "../components/Md"

export function Band({ id, tone, children }: { id?: string; tone: "light" | "dark"; children: ReactNode }) {
  return (
    <section id={id} className={tone === "dark" ? "band dark" : "band light"}>
      {children}
    </section>
  )
}

export function Sheet({ children, className }: { children: ReactNode; className?: string }) {
  return <div className={className ? `band-inner ${className}` : "band-inner"}>{children}</div>
}

export function Block({ id, children = null, className }: { id: string; children?: ReactNode; className?: string }) {
  return (
    <div id={SECTION_IDS.has(id) ? undefined : id} className={className}>
      {children}
    </div>
  )
}

export function SectionHead({
  en,
  countLabel,
  ko,
  statement,
  desc,
}: {
  en: string
  countLabel?: string
  ko: string
  statement?: string
  desc?: ReactNode
}) {
  const fill = useFill()
  return (
    <div className="section-head grid-4-8">
      <div>
        <h2 className="en-title display">{en}</h2>
        <p className="ko-title">{ko}</p>
        {countLabel ? <p className="ko-count">{countLabel}</p> : null}
      </div>
      <div>
        {statement ? <p className="statement">{fill(statement)}</p> : null}
        {desc}
      </div>
    </div>
  )
}

export function BlockTitle({ children }: { children: ReactNode }) {
  const fill = useFill()
  return <h3 className="block-title">{typeof children === "string" ? fill(children) : children}</h3>
}
