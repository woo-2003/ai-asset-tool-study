import { field } from "../blocks"
import { GroupDots } from "../charts/GroupDots"
import { useData } from "../data"
import { indexCounts } from "../counts"
import { Md } from "../components/Md"
import { FieldBlock, Figure, MethodRow } from "../ui/Bits"
import { Band, Block, SectionHead, Sheet } from "../ui/Chrome"

export function Segments() {
  const data = useData()
  const counts = indexCounts(data)
  return (
    <Band id="segments" tone="light">
      <Sheet>
        <SectionHead en="Segments" countLabel={`가설 ${counts.segments}개`} ko="집단 비교" statement={field("segments", "한 줄")} desc={<Md text={field("segments", "설명")} />} />
        <div className="grid-4-8">
          <Block id="segments">
            <FieldBlock label="결과" text={field("segments", "결과")} />
            <FieldBlock label="해석" text={field("segments", "해석")} />
            <FieldBlock label="제안" text={field("segments", "제안")} />
          </Block>
          <Figure caption={`${data.results.n_clean}명, Welch t, Welch ANOVA, Holm 보정`} kind="synthetic">
            <GroupDots rows={data.groups} hypotheses={data.results.hypotheses} />
          </Figure>
        </div>
        <MethodRow names={["Welch t", "Welch ANOVA", "Games–Howell"]} />
      </Sheet>
    </Band>
  )
}
