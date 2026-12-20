import { Children, cloneElement, isValidElement, useCallback, useEffect, useMemo } from "react"
import type { ReactElement, ReactNode } from "react"
import Markdown from "react-markdown"
import remarkGfm from "remark-gfm"
import { buildCalc } from "../calc"
import { useData } from "../data"
import { keepBreaks } from "../fields"
import { fillPlaceholders } from "../placeholders"
import { SmartLink } from "../ui/SmartLink"

function markString(value: string, key: number): ReactNode {
  const parts = value.split(/(\[숫자 없음:[^\]]+\]|\[우영 작성[^\]]*\])/g)
  if (parts.length === 1) return value
  return parts.map((part, index) => {
    if (part.startsWith("[숫자 없음:")) {
      return (
        <span key={`${key}-${index}`} className="missing-number">
          {part}
        </span>
      )
    }
    if (part.startsWith("[우영 작성") && import.meta.env.DEV) {
      return (
        <mark key={`${key}-${index}`} className="author-todo">
          {part}
        </mark>
      )
    }
    return part
  })
}

function decorate(children: ReactNode): ReactNode {
  return Children.map(children, (child, index) => (typeof child === "string" ? markString(child, index) : child))
}

function withMarks(tag: "p" | "li" | "td" | "th" | "strong" | "em" | "h1" | "h2" | "h3" | "h4") {
  function Marked({ children }: { children?: ReactNode }) {
    const Node = tag === "h1" ? "h2" : tag
    return <Node>{decorate(children)}</Node>
  }
  Marked.displayName = tag
  return Marked
}

function columnCount(children: ReactNode): number {
  let count = 0
  let done = false
  const walk = (node: ReactNode, inRow: boolean) => {
    Children.forEach(node, (child) => {
      if (done || !isValidElement<{ children?: ReactNode }>(child)) return
      const type = child.type
      const name = typeof type === "function" && "displayName" in type ? String(type.displayName) : type
      const nextRow = inRow || name === "tr"
      if (nextRow && name === "th") count += 1
      if (name === "tr" && count > 0) done = true
      walk(child.props.children, nextRow)
    })
  }
  walk(children, false)
  return count
}

function nodeName(node: ReactElement): string {
  const type = node.type
  if (typeof type === "function" && "displayName" in type) return String(type.displayName)
  return typeof type === "string" ? type : ""
}

function textOf(node: ReactNode): string {
  if (node == null || typeof node === "boolean") return ""
  if (typeof node === "string" || typeof node === "number") return String(node)
  if (Array.isArray(node)) return node.map(textOf).join("")
  if (isValidElement<{ children?: ReactNode }>(node)) return textOf(node.props.children)
  return ""
}

function labelRows(children: ReactNode, labels: string[]): ReactNode {
  return Children.map(children, (child) => {
    if (!isValidElement<{ children?: ReactNode }>(child)) return child
    const name = nodeName(child)
    if (name === "tr") {
      const cells = Children.toArray(child.props.children)
      const head = cells.some((cell) => isValidElement(cell) && nodeName(cell) === "th")
      if (head) {
        labels.splice(0, labels.length, ...cells.map((cell) => textOf(cell).trim()))
        return child
      }
      let index = 0
      const next = Children.map(child.props.children, (cell) => {
        if (!isValidElement(cell)) return cell
        const labeled = cloneElement(cell, { "data-label": labels[index] ?? "" } as never)
        index += 1
        return labeled
      })
      return cloneElement(child, undefined, next)
    }
    return cloneElement(child, undefined, labelRows(child.props.children, labels))
  })
}

function MdTable({ children }: { children?: ReactNode }) {
  const labels: string[] = []
  const labeled = labelRows(children, labels)
  const columns = labels.length || columnCount(children)
  const wide = columns >= 5 ? "wide-5" : columns >= 3 ? "wide-4" : ""
  const cards = columns >= 3 ? " md-cards" : ""
  return (
    <div className={`table-wrap ${wide}${cards}`.trim()} tabIndex={0} role="group" aria-label="표">
      <table>{labeled}</table>
    </div>
  )
}

const markdownComponents = {
  a: ({ href, children }: { href?: string; children?: ReactNode }) => <SmartLink href={href ?? ""}>{children}</SmartLink>,
  p: withMarks("p"),
  li: withMarks("li"),
  td: ({ children, ...props }: { children?: ReactNode; "data-label"?: string }) => <td data-label={props["data-label"]}>{decorate(children)}</td>,
  th: withMarks("th"),
  strong: withMarks("strong"),
  em: withMarks("em"),
  h1: withMarks("h1"),
  h2: withMarks("h2"),
  h3: withMarks("h3"),
  h4: withMarks("h4"),
  table: MdTable,
}

export function useFill() {
  const data = useData()
  const payload = useMemo(() => ({ results: data.results, metrics: data.metrics, calc: buildCalc(data) }), [data])
  return useCallback(
    (text: string) => {
      const filled = fillPlaceholders(text, payload)
      for (const path of filled.missing) console.error(`[숫자 없음: ${path}]`)
      return filled.text
    },
    [payload],
  )
}

export function Filled({ text, as = "span", className }: { text: string; as?: "span" | "p" | "h3"; className?: string }) {
  const fill = useFill()
  const Node = as
  return <Node className={className}>{fill(text)}</Node>
}

export function Md({ text, className }: { text: string; className?: string }) {
  const data = useData()
  const filled = useMemo(() => {
    const calc = buildCalc(data)
    return fillPlaceholders(keepBreaks(text), { results: data.results, metrics: data.metrics, calc })
  }, [text, data])

  useEffect(() => {
    for (const path of filled.missing) console.error(`[숫자 없음: ${path}]`)
  }, [filled.missing])

  return (
    <div className={className ? `prose ${className}` : "prose"}>
      <Markdown remarkPlugins={[remarkGfm]} components={markdownComponents}>
        {filled.text}
      </Markdown>
    </div>
  )
}
