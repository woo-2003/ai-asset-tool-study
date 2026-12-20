import { field } from "../blocks"
import { WordBars } from "../charts/WordBars"
import { indexCounts } from "../counts"
import { Md } from "../components/Md"
import { useData } from "../data"
import { FieldBlock, Figure, MethodRow, Plate } from "../ui/Bits"
import { Band, Block, SectionHead, Sheet } from "../ui/Chrome"

const CLOUDS = [
  { src: "/data/figures/10_wordcloud_T1.png" as const, caption: "T1 불편했던 경험", alt: "T1 불편했던 경험에서 자주 나온 단어" },
  { src: "/data/figures/10_wordcloud_T2.png" as const, caption: "T2 바라는 개선", alt: "T2 바라는 개선에서 자주 나온 단어" },
  { src: "/data/figures/10_wordcloud_T3.png" as const, caption: "T3 유지할 점", alt: "T3 유지할 점에서 자주 나온 단어" },
]

export function Voices() {
  const data = useData()
  const counts = indexCounts(data)
  return (
    <Band id="voices" tone="light">
      <Sheet>
        <SectionHead en="Voices" countLabel={`${counts.voices}문항`} ko="서술형 의견" statement={field("voice", "한 줄")} desc={<Md text={field("voice", "설명")} />} />
        <div className="grid-4-8">
          <Block id="voice">
            <FieldBlock label="결과" text={field("voice", "결과")} />
            <FieldBlock label="해석" text={field("voice", "해석")} />
          </Block>
          <Figure kind="synthetic"><WordBars tf={data.tf} tfRole={data.tfRole} /></Figure>
        </div>
        <h3 className="mini-title">보조 자료: 워드클라우드</h3>
        <div className="cols-3">
          {CLOUDS.map((item) => (
            <figure key={item.caption}>
              <Plate src={item.src} alt={item.alt} enlarge />
              <figcaption className="caption">{item.caption}</figcaption>
            </figure>
          ))}
        </div>
        <MethodRow names={["TF와 TF-IDF"]} />
      </Sheet>
    </Band>
  )
}
