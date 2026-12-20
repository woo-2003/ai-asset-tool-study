import { FINDINGS_CAPTION, field } from "../blocks"
import { GapBars } from "../charts/GapBars"
import { IpaScatter } from "../charts/IpaScatter"
import { ItemList, PriorityBars } from "../charts/ItemList"
import { Md } from "../components/Md"
import { useData } from "../data"
import { FieldBlock, Figure, MethodRow } from "../ui/Bits"
import { Band, Block, BlockTitle, SectionHead, Sheet } from "../ui/Chrome"
import { indexCounts } from "../counts"

export function Findings() {
  const data = useData()
  const counts = indexCounts(data)
  return (
    <Band id="findings" tone="light">
      <Sheet>
        <SectionHead en="Findings" countLabel={`${counts.findings}개 요소`} ko="중요도와 만족도" statement={field("findings", "한 줄")} desc={<Md text={field("findings", "설명")} />} />
        <div className="callout"><Md text={FINDINGS_CAPTION} /></div>
        <Block id="findings" />
        <div className="grid-4-8">
          <Block id="gap">
            <FieldBlock label="결과" text={field("gap", "결과")} />
            <FieldBlock label="해석" text={field("gap", "해석")} />
          </Block>
          <Figure title="중요도와 만족도의 차이" caption={`${data.results.n_clean}명, 대응표본 t, Holm 보정`} kind="synthetic">
            <GapBars items={data.results.h1} names={data.names} candidates={data.results.candidate} showCi />
          </Figure>
        </div>
        <div className="grid-4-8">
          <Block id="ipa">
            <FieldBlock label="결과" text={field("ipa", "결과")} />
            <FieldBlock label="해석" text={field("ipa", "해석")} />
            <FieldBlock label="제안" text={field("ipa", "제안")} />
          </Block>
          <Figure title="중요도와 만족도 지도(IPA)" kind="synthetic">
            <IpaScatter ipa={data.results.ipa} names={data.names} candidates={data.results.candidate} />
          </Figure>
        </div>
        <MethodRow names={["IPA", "대응표본 t", "Holm"]} />
        <Block id="items">
          <BlockTitle>{field("items", "머리")}</BlockTitle>
          <Md text={field("items", "설명")} />
          <ItemList data={data} />
        </Block>
        <Figure title="우선 선택률" kind="synthetic">
          <PriorityBars data={data} />
        </Figure>
        <Block id="priority_pick">
          <FieldBlock label="결과" text={field("priority_pick", "결과")} />
        </Block>
      </Sheet>
    </Band>
  )
}
