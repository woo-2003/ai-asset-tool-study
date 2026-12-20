import { field } from "../blocks"
import { KanoStack } from "../charts/KanoStack"
import { indexCounts } from "../counts"
import { useData } from "../data"
import { FieldBlock, Figure, MethodRow } from "../ui/Bits"
import { Band, Block, SectionHead, Sheet } from "../ui/Chrome"

export function Kano() {
  const data = useData()
  const counts = indexCounts(data)
  return (
    <Band id="kano" tone="light">
      <Sheet>
        <SectionHead en="Kano" countLabel={`기능 ${counts.kano}개`} ko="새 기능의 종류" statement={field("kano", "한 줄")} />
        <Figure kind="synthetic">
          <KanoStack rows={data.kano} />
        </Figure>
        <div className="grid-2">
          <Block id="kano">
            <FieldBlock label="결과" text={field("kano", "결과")} />
          </Block>
          <FieldBlock label="해석" text={field("kano", "해석")} />
        </div>
        <MethodRow names={["Kano"]} />
      </Sheet>
    </Band>
  )
}
