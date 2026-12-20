export function splitFields(body: string): { lead: string; fields: Record<string, string> } {
  const text = body.replace(/\r\n/g, "\n").trim()
  const index = text.search(/^### /m)
  if (index === -1) return { lead: text, fields: {} }
  const lead = text.slice(0, index).trim()
  const fields: Record<string, string> = {}
  for (const part of text.slice(index).split(/\n(?=### )/)) {
    const match = /^### ([^\n]+)\n?([\s\S]*)$/.exec(part)
    if (!match) continue
    fields[match[1].trim()] = match[2].replace(/\s+$/, "")
  }
  return { lead, fields }
}

export function keepBreaks(text: string): string {
  const lines = text.split("\n")
  return lines
    .map((line, index) => {
      const next = lines[index + 1]
      if (next == null || line === "" || next === "") return line
      if (/^\s*([-+*]|\d+\.\s|\|)/.test(line) || /^\s*([-+*]|\d+\.\s|\|)/.test(next)) return line
      if (line.endsWith("  ")) return line
      return `${line}  `
    })
    .join("\n")
}
