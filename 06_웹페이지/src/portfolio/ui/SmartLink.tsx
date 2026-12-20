import type { ReactNode } from "react"
import { Link } from "react-router-dom"
import { ArrowUpRight } from "lucide-react"

function preloadPrototype() {
  void import("../../prototype/PrototypePage")
}

export function SmartLink({
  href,
  children,
  className,
  id,
}: {
  href: string
  children: ReactNode
  className?: string
  id?: string
}) {
  const preload = href === "/prototype" ? { onMouseEnter: preloadPrototype, onFocus: preloadPrototype } : {}
  if (href.startsWith("/")) {
    return (
      <Link id={id} className={className} to={href} {...preload}>
        {children}
      </Link>
    )
  }
  if (href.startsWith("#")) {
    return (
      <a id={id} className={className} href={href}>
        {children}
      </a>
    )
  }
  if (/^https?:/.test(href)) {
    const card = Boolean(className?.split(/\s+/).includes("output-card"))
    return (
      <a id={id} className={className} href={href} target="_blank" rel="noreferrer">
        {children}
        {card ? null : (
          <>
            <ArrowUpRight size={14} aria-hidden="true" />
            <span className="visually-hidden">(새 창)</span>
          </>
        )}
      </a>
    )
  }
  return (
    <a id={id} className={className} href={href}>
      {children}
    </a>
  )
}
