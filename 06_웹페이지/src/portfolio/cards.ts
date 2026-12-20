import { useEffect } from "react"

export { USED_BLOCKS } from "./blocks"

export function splitCards(markdown: string): { intro: string; cards: Record<string, string> } {
  const text = markdown.replace(/\r\n/g, "\n")
  const parts = text.split(/\n(?=## @)/)
  const cards: Record<string, string> = {}
  for (const part of parts.slice(1)) {
    const match = /^## @(\S+)\n([\s\S]*)$/.exec(part)
    if (!match) continue
    cards[match[1]] = match[2].trim()
  }
  return { intro: parts[0].trim(), cards }
}

export function cardMismatches(cards: Record<string, string>, used: readonly string[]): { onlyContent: string[]; onlyCards: string[] } {
  const have = Object.keys(cards)
  return {
    onlyContent: have.filter((id) => !used.includes(id)),
    onlyCards: used.filter((id) => !cards[id]),
  }
}

export function useCardCheck(cards: Record<string, string>, used: readonly string[]) {
  useEffect(() => {
    if (!import.meta.env.DEV) return
    const { onlyContent, onlyCards } = cardMismatches(cards, used)
    for (const id of onlyContent) console.warn(`본문 @${id}에 해당하는 카드가 없습니다.`)
    for (const id of onlyCards) console.warn(`카드 ${id}의 본문 덩어리가 없습니다.`)
  }, [cards, used])
}
