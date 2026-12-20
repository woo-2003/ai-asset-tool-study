import { field } from "../blocks"
import { bibliographyCount } from "../counts"
import { Filled, Md } from "../components/Md"
import { useData } from "../data"
import { DataTable, OpenLink } from "../ui/Bits"
import { Band, Block, BlockTitle, SectionHead, Sheet } from "../ui/Chrome"

export function Sources() {
  const { tracking, articles } = useData()
  const postings = tracking.filter((row) => row.구분 === "공고" || row.id?.startsWith("P"))
  return (
    <Band id="sources" tone="light">
      <Sheet>
        <SectionHead en="Sources" countLabel={`자료 ${bibliographyCount()}건`} ko="출처와 기록" statement={field("sources", "한 줄")} />
        <div className="grid-2">
          <Block id="papers_global">
            <BlockTitle>{field("papers_global", "머리")}</BlockTitle>
            <div className="hanging"><Md text={field("papers_global", "항목")} /></div>
          </Block>
          <div>
            {(["papers_korea", "public_sources", "class_sources"] as const).map((id) => (
              <Block key={id} id={id}>
                <BlockTitle>{field(id, "머리")}</BlockTitle>
                <div className="hanging"><Md text={field(id, "항목")} /></div>
              </Block>
            ))}
          </div>
        </div>
        <Block id="lists">
          <BlockTitle>{field("lists", "머리")}</BlockTitle>
          <Md text={field("lists", "본문")} />
          <DataTable
            label="공고 목록"
            cards
            rows={postings}
            columns={[
              { key: "id", label: "id", nowrap: true },
              { key: "회사", label: "회사", nowrap: true },
              { key: "제목", label: "제목" },
              { key: "게시일", label: "게시일", nowrap: true },
              { key: "확인일", label: "확인일", nowrap: true },
              { key: "URL", label: "링크", nowrap: true, render: (row) => <OpenLink href={row.URL} /> },
            ]}
          />
          <DataTable
            label="기사 목록"
            cards
            rows={articles}
            columns={[
              { key: "id", label: "id", nowrap: true },
              { key: "시기", label: "시기" },
              { key: "매체", label: "매체" },
              { key: "날짜", label: "날짜", nowrap: true },
              { key: "확인일", label: "확인일", nowrap: true },
              { key: "제목", label: "제목" },
              { key: "URL", label: "링크", nowrap: true, render: (row) => <OpenLink href={row.URL} /> },
            ]}
          />
        </Block>
        <Block id="ai_log">
          <BlockTitle>{field("ai_log", "머리")}</BlockTitle>
          <Md text={field("ai_log", "표")} />
          <p className="caption">
            <Filled text={field("ai_log", "아래")} />
          </p>
        </Block>
      </Sheet>
    </Band>
  )
}
