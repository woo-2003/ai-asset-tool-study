import type { ReactNode } from "react"
import site from "../../../content/site.json"
import methods from "../../../content/methods.md?raw"
import { Filled, Md, useFill } from "../components/Md"
import type { Row } from "../data"
import { methodBody, minusSign } from "../format"
import { SmartLink } from "./SmartLink"

export function FieldBlock({ label, text }: { label: string; text: string }) {
  if (!text) return null
  return (
    <div className="field">
      <p className="field-label">
        <Filled text={label} />
      </p>
      <Md text={text} />
    </div>
  )
}

export function Plain({ text, className }: { text: string; className?: string }) {
  return <Md text={text} className={className} />
}

export function Figure({
  title,
  caption,
  kind,
  children,
}: {
  title?: string
  caption?: string
  kind: "synthetic" | "public"
  children: ReactNode
}) {
  return (
    <figure className="figure">
      {title ? (
        <figcaption className="figure-title">
          <Filled text={title} />
        </figcaption>
      ) : null}
      {children}
      <div className="figure-cap">
        {caption ? (
          <span className="caption">
            <Filled text={caption} />
          </span>
        ) : null}
        <DataBadge kind={kind} />
      </div>
    </figure>
  )
}

const SIZE: Record<string, [number, number]> = {
  "/data/figures/07_E1S_adopt_band.png": [1200, 720],
  "/data/figures/08_coef.png": [1200, 780],
  "/data/figures/11_network.png": [1800, 1350],
  "/data/figures/11_article_network.png": [1800, 1350],
  "/data/figures/10_wordcloud_T1.png": [1200, 720],
  "/data/figures/10_wordcloud_T2.png": [1200, 720],
  "/data/figures/10_wordcloud_T3.png": [1200, 720],
  "/data/screens/1280x720.png": [1280, 720],
  "/data/screens/hero_workspace.png": [2432, 1184],
  "/data/screens/1024x768.png": [1024, 768],
}

export function Plate({ src, alt, frame, enlarge = false }: { src: keyof typeof SIZE; alt: string; frame?: boolean; enlarge?: boolean }) {
  const [width, height] = SIZE[src]
  return (
    <div className={frame ? "shot" : "plate"}>
      <img src={src} alt={alt} width={width} height={height} loading="lazy" decoding="async" />
      {enlarge ? (
        <p className="plate-enlarge">
          <a href={src} target="_blank" rel="noreferrer">
            그림 크게 보기
            <span className="visually-hidden">(새 창)</span>
          </a>
        </p>
      ) : null}
    </div>
  )
}

export function DataBadge({ kind }: { kind: "synthetic" | "public" }) {
  return <span className={kind === "synthetic" ? "badge synthetic" : "badge public"}>{kind === "synthetic" ? "교육용 합성데이터" : "실제 공개 자료"}</span>
}

export function PillButton({ href, children, variant = "primary" }: { href: string; children: ReactNode; variant?: "primary" | "secondary" }) {
  return (
    <SmartLink className={variant === "secondary" ? "pill secondary" : "pill"} href={href}>
      {children}
    </SmartLink>
  )
}

export function Segmented({
  label,
  options,
  value,
  onChange,
  tone = "light",
}: {
  label: string
  options: { value: string; label: string }[]
  value: string
  onChange: (value: string) => void
  tone?: "light" | "dark"
}) {
  return (
    <div className={tone === "dark" ? "segmented dark" : "segmented"} role="group" aria-label={label}>
      {options.map((option) => (
        <button key={option.value} type="button" aria-pressed={value === option.value} onClick={() => onChange(option.value)}>
          {option.label}
        </button>
      ))}
    </div>
  )
}

export function StatusBadge({ value }: { value: string }) {
  const fill = useFill()
  const shown = fill(value)
  const kind = shown.includes("시제품") ? "built" : shown.includes("지킬") ? "keep" : "next"
  return <span className={`status ${kind}`}>{shown}</span>
}

export function Callout({ children }: { children: ReactNode }) {
  const fill = useFill()
  return <div className="callout">{typeof children === "string" ? fill(children) : children}</div>
}

export function BoxNote({ children }: { children: ReactNode }) {
  return <div className="box">{children}</div>
}

export function MethodNote({ name }: { name: string }) {
  return (
    <details className="method-note">
      <summary>
        방법 설명: {name}
        <span className="method-mark" />
      </summary>
      <div className="method-body">
        <Md text={methodBody(methods, name)} />
      </div>
    </details>
  )
}

export function MethodRow({ names }: { names: string[] }) {
  return (
    <div className="method-row">
      {names.map((name) => (
        <MethodNote key={name} name={name} />
      ))}
    </div>
  )
}

export type Column = { key: string; label: string; align?: "left" | "right"; nowrap?: boolean; render?: (row: Row) => ReactNode }

function cellClass(column: Column): string | undefined {
  const names = [column.align === "right" ? "num" : "", column.nowrap ? "nowrap" : ""].filter(Boolean)
  return names.length ? names.join(" ") : undefined
}

function showCell(value: string | undefined): string {
  if (value == null) return ""
  if (/^-?\d+(\.\d+)?(%p|%)?$/.test(value)) return minusSign(value)
  return value
}

export function DataTable({ rows, columns, label, minWidth, cards = false }: { rows: Row[]; columns: Column[]; label: string; minWidth?: number; cards?: boolean }) {
  const wide = columns.length >= 5 ? "wide-5" : "wide-4"
  return (
    <div className={`table-wrap ${wide}${cards ? " md-cards" : ""}`} tabIndex={0} role="group" aria-label={label}>
      <table className="data-table" style={minWidth ? { minWidth } : undefined}>
        <thead>
          <tr>
            {columns.map((column) => (
              <th key={column.key} className={cellClass(column)}>
                {column.label}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {rows.map((row, index) => (
            <tr key={index}>
              {columns.map((column) => (
                <td key={column.key} className={cellClass(column)} data-label={column.label}>
                  {column.render ? column.render(row) : showCell(row[column.key])}
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}

export function OpenLink({ href }: { href: string }) {
  if (!href) return <>준비 중</>
  return (
    <a href={href} target="_blank" rel="noreferrer">
      열기
    </a>
  )
}

export function TextLink({ href, label }: { href: string; label: string; external?: boolean }) {
  if (!href) return <span>{label} 준비 중</span>
  return <SmartLink href={href}>{label}</SmartLink>
}

export const siteUrls = site
