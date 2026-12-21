'use client';

import { Tooltip, TooltipContent, TooltipTrigger } from '@/components/ui/tooltip';
import type { Citation } from '@/types/murshid';

export function CitationMarker({ index, citation }: { index: number; citation: Citation }) {
  const pageLabel = citation.page_number != null ? ` · صفحة ${citation.page_number}` : '';

  return (
    <Tooltip>
      <TooltipTrigger
        render={
          <button
            type='button'
            className='text-primary mx-0.5 inline-flex translate-y-[-0.15em] items-center rounded-sm px-0.5 align-baseline text-xs font-medium underline-offset-2 hover:underline focus-visible:ring-ring/50 focus-visible:ring-[3px] focus-visible:outline-none'
            aria-label={`المصدر ${index}: ${citation.filename}`}
          />
        }
      >
        [{index}]
      </TooltipTrigger>
      <TooltipContent className='max-w-sm flex-col items-start gap-1 py-2 text-start'>
        <p className='font-medium'>
          {citation.filename}
          {pageLabel}
        </p>
        <p className='text-background/80 leading-relaxed'>{citation.snippet}</p>
      </TooltipContent>
    </Tooltip>
  );
}
