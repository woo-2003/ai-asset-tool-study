import { field } from "../blocks"
import { useData } from "../data"
import { Filled, Md, useFill } from "../components/Md"
import { FieldBlock, TextLink } from "../ui/Bits"
import { Band, Block, BlockTitle, SectionHead, Sheet } from "../ui/Chrome"

function newsItems(text: string) {
  return text
    .split("\n")
    .filter((line) => line.trim().startsWith("- "))
    .map((line) => {
      const match = /^\s*-\s+\*\*(.+?)\*\*\s*·\s*(.*)$/.exec(line)
      return match ? { title: match[1], body: match[2] } : { title: line, body: "" }
    })
}

export function Role() {
  const { tracking } = useData()
  const fill = useFill()
  const postingUrl = tracking.find((row) => row.id === "P01")?.URL ?? ""
  return (
    <Band id="role" tone="light">
      <Sheet>
        <SectionHead en="Role" ko="지원 직무" statement={field("intro", "한 줄")} desc={<Md text={field("intro", "설명")} />} />
        <Block id="intro" />
        <div className="box grid-4-8" style={{ marginTop: 32 }}>
          <Block id="posting">
            <h3 className="block-title">
              <Filled text={field("posting", "머리")} />
            </h3>
            <Md text={field("posting", "본문")} />
            <p className="caption">
              <Filled text={field("posting", "날짜")} /> <TextLink href={postingUrl} label="공고 원문 보기(마감)" external />
            </p>
            <div className="callout"><Md text={field("posting", "경계")} /></div>
          </Block>
          <Block id="posting_fit">
            <BlockTitle>{field("posting_fit", "머리")}</BlockTitle>
            <Md text={field("posting_fit", "표")} />
            <p className="caption">
              <Filled text={field("posting_fit", "아래")} />
            </p>
          </Block>
        </div>
        <Block id="business">
          <BlockTitle>{field("business", "머리")}</BlockTitle>
          <div className="grid-4-8">
            <div>
              <Md text={field("business", "본문")} />
              <FieldBlock label="방향" text={field("business", "방향")} />
            </div>
            <div>
              <Md text={field("business", "표")} />
              <p className="caption">
                <Filled text={field("business", "출처")} />
              </p>
            </div>
          </div>
        </Block>
        <Block id="ai_news">
          <BlockTitle>{field("ai_news", "머리")}</BlockTitle>
          <div className="cols-3">
            {newsItems(fill(field("ai_news", "항목"))).map((item) => (
              <div key={item.title} className="news-col">
                <h3>{item.title}</h3>
                <p className="card-body">{item.body}</p>
              </div>
            ))}
          </div>
          <p className="caption">
            <Filled text={field("ai_news", "아래")} />
          </p>
        </Block>
        <Block id="motivation">
          <BlockTitle>{field("motivation", "머리")}</BlockTitle>
          <div className="motivation"><Md text={field("motivation", "본문")} /></div>
        </Block>
        <Block id="capabilities">
          <BlockTitle>{field("capabilities", "머리")}</BlockTitle>
          <Md text={field("capabilities", "설명")} />
          <Md text={field("capabilities", "표")} />
        </Block>
        <details>
          <summary>지금까지의 경험과 프로젝트 자세히 보기</summary>
          <Block id="experience">
            <BlockTitle>{field("experience", "머리")}</BlockTitle>
            <Md text={field("experience", "설명")} />
            <Md text={field("experience", "표")} />
            <FieldBlock label="부족한 점" text={field("experience", "부족한 점")} />
          </Block>
          <Block id="projects">
            <BlockTitle>{field("projects", "머리")}</BlockTitle>
            <Md text={field("projects", "표")} />
          </Block>
        </details>
      </Sheet>
    </Band>
  )
}
