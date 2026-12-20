import { field } from "../blocks"
import { ArticleKeyterms, ArticlePeriod } from "../charts/ArticleCharts"
import { TfidfBars } from "../charts/TfidfBars"
import { indexCounts } from "../counts"
import { Md } from "../components/Md"
import { useData } from "../data"
import { DataTable, FieldBlock, Figure, Plate } from "../ui/Bits"
import { Band, Block, BlockTitle, SectionHead, Sheet } from "../ui/Chrome"

export function Market() {
  const data = useData()
  const counts = indexCounts(data)
  return (
    <Band id="market" tone="light">
      <Sheet>
        <SectionHead en="Market" countLabel={`공고와 기사 ${counts.market}건`} ko="공고와 기사" statement={field("market", "한 줄")} desc={<Md text={field("market", "설명")} />} />
        <Block id="industry">
          <BlockTitle>{field("industry", "머리")}</BlockTitle>
          <div className="grid-2">
            <Md text={field("industry", "본문")} />
            <FieldBlock label="최신 조사" text={field("industry", "최신 조사")} />
          </div>
        </Block>
        <Block id="requirements">
          <BlockTitle>{field("requirements", "머리")}</BlockTitle>
          <Md text={field("requirements", "본문")} />
        </Block>
        <div className="grid-2">
          <div>
            <Figure title="P01" kind="public"><TfidfBars rows={data.tfidf} mode="P01" keyterms={data.articleKeyterms} /></Figure>
            <Block id="tfidf">
              <FieldBlock label="결과" text={field("tfidf", "결과")} />
              <FieldBlock label="해석" text={field("tfidf", "해석")} />
            </Block>
          </div>
          <div>
            <Figure title="넥슨 vs 나머지" kind="public"><TfidfBars rows={data.tfidf} mode="넥슨평균-나머지평균" keyterms={data.articleKeyterms} /></Figure>
            <Block id="nexon_vs_others">
              <FieldBlock label="결과" text={field("nexon_vs_others", "결과")} />
              <FieldBlock label="해석" text={field("nexon_vs_others", "해석")} />
            </Block>
          </div>
        </div>
        <div className="grid-4-8">
          <Block id="network">
            <FieldBlock label="결과" text={field("network", "결과")} />
            <FieldBlock label="해석" text={field("network", "해석")} />
          </Block>
          <Plate src="/data/figures/11_network.png" alt="채용 공고 단어가 함께 나온 연결" enlarge />
        </div>
        <Block id="links">
          <BlockTitle>{field("links", "머리")}</BlockTitle>
          <Md text={field("links", "설명")} />
          <DataTable
            label="공고 문장과 설문 항목"
            rows={data.postingLinks}
            columns={[
              { key: "출처", label: "출처" },
              { key: "문장(요지)", label: "문장(요지)" },
              { key: "연결한 설문 항목", label: "연결한 설문 항목" },
              { key: "분석과 기획에서 쓰는 곳", label: "분석과 기획에서 쓰는 곳" },
            ]}
          />
        </Block>
        <Figure kind="public"><ArticlePeriod results={data.results} /></Figure>
        <div className="grid-2">
          <Block id="article_period">
            <FieldBlock label="결과" text={field("article_period", "결과")} />
          </Block>
          <FieldBlock label="해석" text={field("article_period", "해석")} />
        </div>
        <div className="grid-4-8">
          <Block id="article_keyterms">
            <FieldBlock label="결과" text={field("article_keyterms", "결과")} />
            <FieldBlock label="해석" text={field("article_keyterms", "해석")} />
          </Block>
          <Figure kind="public"><ArticleKeyterms tfidf={data.tfidf} keyterms={data.articleKeyterms} /></Figure>
        </div>
        <div className="grid-4-8">
          <Block id="article_network">
            <FieldBlock label="결과" text={field("article_network", "결과")} />
            <FieldBlock label="해석" text={field("article_network", "해석")} />
          </Block>
          <Plate src="/data/figures/11_article_network.png" alt="기사 단어가 같은 문장에 함께 나온 연결" enlarge />
        </div>
        <Block id="copyright" className="note-box">
          <BlockTitle>{field("copyright", "머리")}</BlockTitle>
          <Md text={field("copyright", "본문")} />
        </Block>
      </Sheet>
    </Band>
  )
}
