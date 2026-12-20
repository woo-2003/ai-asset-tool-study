import { BLOCKS, field } from "../blocks"
import { ExclusionFlow, RespondentBars } from "../charts/ArticleCharts"
import { Filled, Md } from "../components/Md"
import { useData } from "../data"
import { formatMean, formatPLabel, simTestLabel } from "../format"
import { DataTable, FieldBlock, PillButton, TextLink, siteUrls } from "../ui/Bits"
import { Band, Block, BlockTitle, SectionHead, Sheet } from "../ui/Chrome"
import type { Row } from "../data"

const EFFECT: Record<string, string> = { omega2: "ω²", rho: "ρ", "Hedges g": "Hedges g", "Wald F": "Wald F" }

function testName(test: string): string {
  if (test === "spearman") return "스피어만"
  if (test.includes("Wald") || test.includes("HC3")) return "OLS(HC3) Wald F"
  return test
}

function HypothesesTable() {
  const { results, names } = useData()
  const rows: Row[] = results.hypotheses.map((row) => ({
    가설: simTestLabel(row.id, names),
    검정: testName(row.test),
    p: formatPLabel(row.p_holm),
    효과: formatMean(row.effect),
    효과이름: EFFECT[row.effect_name] ?? row.effect_name,
    방향: row.direction ?? "",
  }))
  return (
    <DataTable
      label="가설"
      rows={rows}
      columns={[
        { key: "가설", label: "가설" },
        { key: "검정", label: "검정" },
        { key: "p", label: "p" },
        { key: "효과", label: "효과", align: "right" },
        { key: "효과이름", label: "효과 이름" },
        { key: "방향", label: "방향" },
      ]}
    />
  )
}

function PlantedTable() {
  const { simRows, names } = useData()
  const planted = new Map<string, string>()
  for (const row of simRows) if (!planted.has(row.검정)) planted.set(row.검정, row.기대)
  return (
    <DataTable
      label="심어 둔 정답"
      rows={[...planted.entries()].map(([검정, 기대]) => ({ 검정: simTestLabel(검정, names), 기대 }))}
      columns={[
        { key: "검정", label: "검정" },
        { key: "기대", label: "심어 둔 정답" },
      ]}
    />
  )
}

const ORDER = [
  "questions",
  "survey",
  "hypotheses",
  "planted",
  "cleaning",
  "data_sample",
  "data_denominator",
  "data_tests",
  "data_text",
  "data_reproduce",
  "data_display",
  "limits",
  "code_data",
  "revision",
  "ai_process",
] as const

export function Method() {
  const data = useData()
  return (
    <Band id="method" tone="light">
      <Sheet>
        <SectionHead
          en="Method"
          ko="자료와 방법"
          statement={field("method", "한 줄")}
          desc={
            <>
              <Md text={field("method", "본문")} />
              <FieldBlock label="합성 설문 데이터" text={field("method", "합성 설문 데이터")} />
            </>
          }
        />
        <div className="grid-2 method-grid">
          {ORDER.map((id) => {
            const wide = id === "hypotheses" || id === "planted" || id === "data_sample" || Object.values(BLOCKS.get(id)?.fields ?? {}).some((text) => text.includes("\n|"))
            return (
              <Block key={id} id={id} className={wide ? "wide" : undefined}>
                <BlockTitle>{field(id, "머리")}</BlockTitle>
                <Md text={field(id, "본문")} />
                <Md text={field(id, "항목")} />
                <Md text={field(id, "단계")} />
                {id === "survey" && siteUrls.surveyUrl ? (
                  <PillButton href={siteUrls.surveyUrl} variant="secondary">
                    설문지 보기
                  </PillButton>
                ) : null}
                {id === "survey" && !siteUrls.surveyUrl ? <p>설문지 준비 중</p> : null}
                {id === "hypotheses" ? <HypothesesTable /> : null}
                {id === "planted" ? <PlantedTable /> : null}
                {id === "cleaning" ? <ExclusionFlow rows={data.exclusion} /> : null}
                {id === "data_sample" ? <RespondentBars rows={data.respondents} /> : null}
                {id === "data_reproduce" ? (
                  <>
                    <p className="pill-row">
                      {siteUrls.sheetUrl ? (
                        <PillButton href={siteUrls.sheetUrl} variant="secondary">
                          설문 응답 시트 열기
                        </PillButton>
                      ) : (
                        <span>설문 응답 시트 준비 중</span>
                      )}
                      {siteUrls.colabUrl ? (
                        <PillButton href={siteUrls.colabUrl} variant="secondary">
                          Colab 노트북 열기
                        </PillButton>
                      ) : (
                        <span>Colab 준비 중</span>
                      )}
                    </p>
                    <p className="caption">
                      <Filled text={field(id, "실행 기록")} />
                    </p>
                    <p className="caption">
                      <Filled text={field(id, "원본 해시")} />
                    </p>
                  </>
                ) : null}
                {id === "code_data" ? (
                  <p>
                    <TextLink href={siteUrls.repoUrl} label="코드" external />{" "}
                    <TextLink href={siteUrls.driveUrl} label="데이터" external />{" "}
                    <TextLink href={siteUrls.colabUrl} label="Colab" external />{" "}
                    <TextLink href={siteUrls.surveyUrl} label="설문" external />
                  </p>
                ) : null}
                {id === "revision" ? (
                  <p className="caption">
                    <Filled text={field(id, "확인 범위")} />
                  </p>
                ) : null}
                {id === "ai_process" ? <FieldBlock label="본인 수행 범위" text={field(id, "본인 수행 범위")} /> : null}
                {id === "survey" ? (
                  <p className="caption">
                    <Filled text={field(id, "버전")} />
                  </p>
                ) : null}
              </Block>
            )
          })}
        </div>
      </Sheet>
    </Band>
  )
}
