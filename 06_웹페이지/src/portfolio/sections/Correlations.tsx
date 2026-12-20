import { field } from "../blocks"
import { CorrHeatmap, OutcomeBars } from "../charts/CorrHeatmap"
import { indexCounts } from "../counts"
import { useData } from "../data"
import { Filled, Md } from "../components/Md"
import { FieldBlock, Figure, MethodRow, Plate } from "../ui/Bits"
import { Band, Block, SectionHead, Sheet } from "../ui/Chrome"

export function Correlations() {
  const data = useData()
  const counts = indexCounts(data)
  return (
    <Band id="correlations" tone="light">
      <Sheet>
        <SectionHead en="Correlations" countLabel={`${counts.correlations}쌍`} ko="점수 간 상관" statement={field("correlations", "한 줄")} desc={<Md text={field("correlations", "설명")} />} />
        <div className="grid-6-6">
          {(["summary_corr", "summary_outcomes"] as const).map((id) => (
            <Block key={id} id={id}>
              <h3 className="mini-title">
                <Filled text={field(id, "제목")} />
              </h3>
              <Md text={field(id, "본문")} />
            </Block>
          ))}
        </div>
        <div className="grid-4-8">
          <Block id="corr">
            <FieldBlock label="결과" text={field("corr", "결과")} />
            <FieldBlock label="해석" text={field("corr", "해석")} />
          </Block>
          <Figure kind="synthetic"><CorrHeatmap rows={data.corrSat} /></Figure>
        </div>
        <div className="grid-4-8">
          <Block id="outcomes">
            <FieldBlock label="결과" text={field("outcomes", "결과")} />
            <FieldBlock label="해석" text={field("outcomes", "해석")} />
          </Block>
          <Figure kind="synthetic"><OutcomeBars rows={data.corrOut} /></Figure>
        </div>
        <div className="grid-2">
          <div>
            <Plate src="/data/figures/07_E1S_adopt_band.png" alt="E1 만족도와 채택 시간의 관계를 구간으로 나눈 그림" enlarge />
            <Block id="h7">
              <FieldBlock label="결과" text={field("h7", "결과")} />
              <FieldBlock label="해석" text={field("h7", "해석")} />
            </Block>
          </div>
          <div>
            <Plate src="/data/figures/08_coef.png" alt="H8 회귀 계수와 신뢰구간" enlarge />
            <Block id="h8">
              <FieldBlock label="결과" text={field("h8", "결과")} />
              <FieldBlock label="해석" text={field("h8", "해석")} />
            </Block>
          </div>
        </div>
        <MethodRow names={["스피어만", "순열검정", "OLS와 HC3"]} />
      </Sheet>
    </Band>
  )
}
