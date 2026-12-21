export type CitedAnswerPart =
  | { type: 'text'; value: string }
  | { type: 'citation'; index: number };

const MARKER_RE = /\[(\d+)\]/g;

export function splitCitedAnswer(content: string, citationCount: number): CitedAnswerPart[] {
  const parts: CitedAnswerPart[] = [];
  let lastIndex = 0;

  for (const match of content.matchAll(MARKER_RE)) {
    const markerIndex = match.index ?? 0;
    if (markerIndex > lastIndex) {
      parts.push({ type: 'text', value: content.slice(lastIndex, markerIndex) });
    }
    const index = Number(match[1]);
    if (index >= 1 && index <= citationCount) {
      parts.push({ type: 'citation', index });
    }
    lastIndex = markerIndex + match[0].length;
  }

  if (lastIndex < content.length) {
    parts.push({ type: 'text', value: content.slice(lastIndex) });
  }

  return parts;
}

export function hasValidCitationMarker(content: string, citationCount: number): boolean {
  return splitCitedAnswer(content, citationCount).some((part) => part.type === 'citation');
}

export function citationMarkerKey(
  citation: { chunk_id: number; document_id: number },
  index: number
): string {
  return `${index}-${citation.chunk_id}-${citation.document_id}`;
}

export function embedCitationTokens(content: string, citationCount: number): string {
  return content.replace(MARKER_RE, (marker, digits: string) => {
    const index = Number(digits);
    if (index >= 1 && index <= citationCount) {
      return `\uE000${index}\uE001`;
    }
    return '';
  });
}
