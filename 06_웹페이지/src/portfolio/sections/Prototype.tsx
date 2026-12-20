import { field } from "../blocks"
import { indexCounts } from "../counts"
import { Filled, Md, useFill } from "../components/Md"
import { useData } from "../data"
import { PillButton, Plate } from "../ui/Bits"
import { Band, Block, SectionHead, Sheet } from "../ui/Chrome"

export function Prototype() {
  const data = useData()
  const fill = useFill()
  const counts = indexCounts(data)
  const steps = fill(field("prototype", "단계"))
    .split("\n")
    .map((line) => line.trim())
    .filter((line) => /^\d+\./.test(line))
    .map((line) => {
      const body = line.replace(/^\d+\.\s*/, "")
      const [title, ...rest] = body.split(" · ")
      return { no: line.match(/^\d+/)?.[0] ?? "", title, body: rest.join(", ") }
    })
  return (
    <Band id="prototype" tone="dark">
      <Sheet>
        <SectionHead en="Prototype" countLabel={`${counts.prototype}단계`} ko="시제품" statement={field("prototype", "한 줄")} desc={<Md text={field("prototype", "본문")} />} />
        <div className="cols-4 step-grid">
          {steps.map((step) => (
            <div key={step.no} className="step">
              <p className="step-no">{step.no}</p>
              <h3>{step.title}</h3>
              <p>{step.body}</p>
            </div>
          ))}
        </div>
        <div className="grid-6-6">
          <Plate src="/data/screens/1280x720.png" alt="시제품 화면 1280×720" frame />
          <Plate src="/data/screens/1024x768.png" alt="시제품 화면 1024×768" frame />
        </div>
        <p className="caption">시제품 화면 1280×720, 1024×768, 모의 생성</p>
        <PillButton href="/prototype">시제품 써 보기</PillButton>
        <div className="grid-2">
          <Block id="prototype">
            <Md text={field("prototype", "확인")} />
          </Block>
          <p className="caption">
            <Filled text={field("prototype", "아래")} />
          </p>
        </div>
      </Sheet>
    </Band>
  )
}
