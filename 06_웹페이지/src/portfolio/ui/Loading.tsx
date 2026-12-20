import { useEffect, useState } from "react"

export function Loading({ label = "불러오는 중", visible = false }: { label?: string; visible?: boolean }) {
  const [show, setShow] = useState(false)
  useEffect(() => {
    const timer = window.setTimeout(() => setShow(true), 400)
    return () => window.clearTimeout(timer)
  }, [])
  if (!show) return null
  return (
    <div className="loading-skel" role="status">
      {visible ? <p>{label}</p> : <span className="visually-hidden">{label}</span>}
      <div className="skel-line skel-title" />
      <div className="skel-line" />
      <div className="skel-line" />
      <div className="skel-line" />
      <div className="skel-figure" />
    </div>
  )
}
