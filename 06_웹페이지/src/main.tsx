import { StrictMode } from "react"
import { createRoot } from "react-dom/client"
import "pretendard/dist/web/variable/pretendardvariable-dynamic-subset.css"
import "@fontsource-variable/archivo/wdth.css"
import { App } from "./App"

const root = document.getElementById("root")
if (!root) throw new Error("root가 없습니다.")
createRoot(root).render(
  <StrictMode>
    <App />
  </StrictMode>,
)
