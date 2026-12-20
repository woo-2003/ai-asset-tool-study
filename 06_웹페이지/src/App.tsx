import { lazy, Suspense } from "react"
import { BrowserRouter, Route, Routes } from "react-router-dom"
import type { PortfolioData } from "./portfolio/data"
import { AnalysisPage, CasePage, DesignPage, MethodPage, NotFoundPage, RolePage } from "./portfolio/pages"
import { SiteLayout } from "./portfolio/SiteLayout"
import { Loading } from "./portfolio/ui/Loading"
import "./styles/app.css"

const PrototypePage = lazy(() => import("./prototype/PrototypePage").then((module) => ({ default: module.PrototypePage })))

export function SiteRoutes({ initial = null }: { initial?: PortfolioData | null }) {
  return (
    <Routes>
      <Route element={<SiteLayout initial={initial} />}>
        <Route index element={<CasePage />} />
        <Route path="role" element={<RolePage />} />
        <Route path="analysis" element={<AnalysisPage />} />
        <Route path="design" element={<DesignPage />} />
        <Route path="method" element={<MethodPage />} />
        <Route path="*" element={<NotFoundPage />} />
      </Route>
      <Route
        path="/prototype"
        element={
          <Suspense fallback={<Loading label="시제품을 여는 중" visible />}>
            <PrototypePage />
          </Suspense>
        }
      />
    </Routes>
  )
}

export function App() {
  return (
    <BrowserRouter>
      <SiteRoutes />
    </BrowserRouter>
  )
}
