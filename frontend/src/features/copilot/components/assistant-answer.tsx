'use client';

import {
  Children,
  cloneElement,
  createContext,
  isValidElement,
  use,
  type ReactElement,
  type ReactNode
} from 'react';
import Markdown from 'react-markdown';

import { TooltipProvider } from '@/components/ui/tooltip';
import type { Citation } from '@/types/murshid';
import { citationMarkerKey, embedCitationTokens, hasValidCitationMarker } from '../lib/cited-answer';
import { CitationMarker } from './citation-marker';

const TOKEN_RE = /\uE000(\d+)\uE001/g;
const CitedCitationsContext = createContext<Citation[]>([]);

function CitedText({ value }: { value: string }) {
  const citations = use(CitedCitationsContext);
  const nodes: ReactNode[] = [];
  let lastIndex = 0;

  for (const match of value.matchAll(TOKEN_RE)) {
    const markerIndex = match.index ?? 0;
    if (markerIndex > lastIndex) {
      nodes.push(value.slice(lastIndex, markerIndex));
    }
    const index = Number(match[1]);
    const citation = citations[index - 1];
    if (citation) {
      nodes.push(
        <CitationMarker key={`cite-${index}-${markerIndex}`} index={index} citation={citation} />
      );
    }
    lastIndex = markerIndex + match[0].length;
  }

  if (lastIndex < value.length) {
    nodes.push(value.slice(lastIndex));
  }

  return nodes;
}

function replaceCitationTokens(children: ReactNode): ReactNode {
  return Children.map(children, (child) => {
    if (typeof child === 'string') {
      return <CitedText value={child} />;
    }
    if (isValidElement<{ children?: ReactNode }>(child) && child.props.children != null) {
      return cloneElement(
        child as ReactElement<{ children?: ReactNode }>,
        undefined,
        replaceCitationTokens(child.props.children)
      );
    }
    return child;
  });
}

function CitedParagraph({ children }: { children?: ReactNode }) {
  return <span className='whitespace-pre-wrap'>{replaceCitationTokens(children)}</span>;
}

function CitedStrong({ children }: { children?: ReactNode }) {
  return <strong>{replaceCitationTokens(children)}</strong>;
}

function CitedEmphasis({ children }: { children?: ReactNode }) {
  return <em>{replaceCitationTokens(children)}</em>;
}

function CitedItem({ children }: { children?: ReactNode }) {
  return <li>{replaceCitationTokens(children)}</li>;
}

function CitedHeadingOne({ children }: { children?: ReactNode }) {
  return <h1>{replaceCitationTokens(children)}</h1>;
}

function CitedHeadingTwo({ children }: { children?: ReactNode }) {
  return <h2>{replaceCitationTokens(children)}</h2>;
}

function CitedHeadingThree({ children }: { children?: ReactNode }) {
  return <h3>{replaceCitationTokens(children)}</h3>;
}

const MARKDOWN_COMPONENTS = {
  p: CitedParagraph,
  strong: CitedStrong,
  em: CitedEmphasis,
  li: CitedItem,
  h1: CitedHeadingOne,
  h2: CitedHeadingTwo,
  h3: CitedHeadingThree
};

export function AssistantAnswer({
  content,
  citations
}: {
  content: string;
  citations: Citation[];
}) {
  const showFallback = citations.length > 0 && !hasValidCitationMarker(content, citations.length);

  return (
    <TooltipProvider>
      <CitedCitationsContext value={citations}>
        <div dir='auto' className='flex flex-col gap-2'>
          <div className='leading-relaxed [&_h1]:mb-2 [&_h1]:text-base [&_h1]:font-semibold [&_h2]:mb-2 [&_h2]:text-base [&_h2]:font-semibold [&_h3]:mb-2 [&_h3]:text-sm [&_h3]:font-semibold [&_li]:ms-4 [&_ol]:list-decimal [&_p]:mb-2 [&_p:last-child]:mb-0 [&_strong]:font-semibold [&_ul]:list-disc'>
            <Markdown components={MARKDOWN_COMPONENTS}>
              {embedCitationTokens(content, citations.length)}
            </Markdown>
          </div>
          {showFallback ? (
            <div className='flex flex-wrap gap-1'>
              {citations.map((citation, index) => (
                <CitationMarker
                  key={citationMarkerKey(citation, index)}
                  index={index + 1}
                  citation={citation}
                />
              ))}
            </div>
          ) : null}
        </div>
      </CitedCitationsContext>
    </TooltipProvider>
  );
}
