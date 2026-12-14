'use client';

import { useMutation, useQuery, useQueryClient, useSuspenseQuery } from '@tanstack/react-query';
import { useMemo, useState } from 'react';
import { toast } from 'sonner';

import { Icons } from '@/components/icons';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import {
  Empty,
  EmptyDescription,
  EmptyHeader,
  EmptyMedia,
  EmptyTitle
} from '@/components/ui/empty';
import { ScrollArea } from '@/components/ui/scroll-area';
import { Textarea } from '@/components/ui/textarea';
import { cn } from '@/lib/utils';
import type { ChatMessage, Citation } from '@/types/murshid';
import { copilotQueries } from '../api/queries';
import { askQuestion, createConversation } from '../api/service';

function asCitations(message: ChatMessage): Citation[] {
  if (!Array.isArray(message.citations)) return [];
  return message.citations.flatMap((item) => {
    if (!item || typeof item !== 'object') return [];
    const citation = item as Partial<Citation>;
    if (
      typeof citation.chunk_id !== 'number' ||
      typeof citation.document_id !== 'number' ||
      typeof citation.filename !== 'string' ||
      typeof citation.snippet !== 'string'
    ) {
      return [];
    }
    return [
      {
        chunk_id: citation.chunk_id,
        document_id: citation.document_id,
        filename: citation.filename,
        page_number: citation.page_number ?? null,
        snippet: citation.snippet
      }
    ];
  });
}

export function CopilotPage({ workspaceId }: { workspaceId: number }) {
  const queryClient = useQueryClient();
  const [activeId, setActiveId] = useState<number | null>(null);
  const [question, setQuestion] = useState('');

  const conversationsQuery = useSuspenseQuery(copilotQueries.conversations(workspaceId));
  const conversations = conversationsQuery.data;
  const selectedId = activeId ?? conversations[0]?.id ?? null;

  const messagesQuery = useQuery({
    ...copilotQueries.messages(workspaceId, selectedId ?? 0),
    enabled: Boolean(selectedId)
  });

  const createMutation = useMutation({
    mutationFn: () => createConversation(workspaceId, { title: 'New conversation' }),
    onSuccess: async (conversation) => {
      await queryClient.invalidateQueries({
        queryKey: copilotQueries.conversations(workspaceId).queryKey
      });
      setActiveId(conversation.id);
    },
    onError: (error) => {
      toast.error(error instanceof Error ? error.message : 'Unable to create a conversation');
    }
  });

  const askMutation = useMutation({
    mutationFn: async (value: string) => {
      let conversationId = selectedId;
      if (!conversationId) {
        const conversation = await createConversation(workspaceId, { title: value.slice(0, 80) });
        conversationId = conversation.id;
        setActiveId(conversation.id);
      }
      return askQuestion(workspaceId, conversationId, { question: value });
    },
    onSuccess: async (result) => {
      setQuestion('');
      await Promise.all([
        queryClient.invalidateQueries({
          queryKey: copilotQueries.conversations(workspaceId).queryKey
        }),
        queryClient.invalidateQueries({
          queryKey: copilotQueries.messages(workspaceId, result.conversation_id).queryKey
        })
      ]);
    },
    onError: (error) => {
      toast.error(error instanceof Error ? error.message : 'Unable to answer the question');
    }
  });

  const messages = messagesQuery.data ?? [];
  const selected = useMemo(
    () => conversations.find((item) => item.id === selectedId) ?? null,
    [conversations, selectedId]
  );

  return (
    <div className='grid min-h-[70vh] gap-4 lg:grid-cols-[18rem_minmax(0,1fr)]'>
      <aside className='flex min-h-0 flex-col rounded-xl border'>
        <div className='flex items-center justify-between gap-2 border-b p-3'>
          <p className='text-sm font-medium'>Conversations</p>
          <Button
            size='sm'
            variant='outline'
            onClick={() => createMutation.mutate()}
            disabled={createMutation.isPending}
          >
            <Icons.add />
            New
          </Button>
        </div>
        <ScrollArea className='flex-1'>
          <div className='flex flex-col gap-1 p-2'>
            {conversations.length === 0 ? (
              <p className='text-muted-foreground px-2 py-6 text-sm'>
                Start a cited question to create the first conversation.
              </p>
            ) : (
              conversations.map((conversation) => (
                <button
                  key={conversation.id}
                  type='button'
                  onClick={() => setActiveId(conversation.id)}
                  className={cn(
                    'rounded-lg px-3 py-2 text-left text-sm transition-colors',
                    conversation.id === selectedId
                      ? 'bg-muted font-medium'
                      : 'hover:bg-muted/50 text-muted-foreground'
                  )}
                >
                  <span className='line-clamp-2'>{conversation.title}</span>
                </button>
              ))
            )}
          </div>
        </ScrollArea>
      </aside>

      <section className='flex min-h-0 flex-col rounded-xl border'>
        <div className='border-b px-4 py-3'>
          <p className='font-medium'>{selected?.title ?? 'Copilot'}</p>
          <p className='text-muted-foreground text-sm'>
            Answers stay tied to workspace documents through citations.
          </p>
        </div>

        <ScrollArea className='min-h-0 flex-1'>
          <div className='flex flex-col gap-4 p-4'>
            {!selectedId || messages.length === 0 ? (
              <Empty className='border-0'>
                <EmptyHeader>
                  <EmptyMedia variant='icon'>
                    <Icons.sparkles />
                  </EmptyMedia>
                  <EmptyTitle>Ask the knowledge base</EmptyTitle>
                  <EmptyDescription>
                    Upload ready documents first, then ask a question. Citations appear under each
                    answer.
                  </EmptyDescription>
                </EmptyHeader>
              </Empty>
            ) : (
              messages.map((message) => {
                const citations = asCitations(message);
                const mine = message.role === 'user';
                return (
                  <article
                    key={message.id}
                    className={cn(
                      'max-w-3xl rounded-xl px-4 py-3 text-sm',
                      mine ? 'bg-primary text-primary-foreground ml-auto' : 'bg-muted'
                    )}
                  >
                    <p className='whitespace-pre-wrap'>{message.content}</p>
                    {!mine && citations.length > 0 && (
                      <div className='mt-3 flex flex-col gap-2'>
                        {citations.map((citation) => (
                          <div
                            key={`${citation.chunk_id}-${citation.document_id}`}
                            className='bg-background/70 rounded-lg border p-2'
                          >
                            <div className='mb-1 flex flex-wrap items-center gap-2'>
                              <Badge variant='outline'>{citation.filename}</Badge>
                              {citation.page_number != null && (
                                <span className='text-muted-foreground text-xs'>
                                  Page {citation.page_number}
                                </span>
                              )}
                            </div>
                            <p className='text-muted-foreground text-xs'>{citation.snippet}</p>
                          </div>
                        ))}
                      </div>
                    )}
                  </article>
                );
              })
            )}
          </div>
        </ScrollArea>

        <form
          className='flex flex-col gap-2 border-t p-3'
          onSubmit={(event) => {
            event.preventDefault();
            const value = question.trim();
            if (!value || askMutation.isPending) return;
            askMutation.mutate(value);
          }}
        >
          <Textarea
            value={question}
            onChange={(event) => setQuestion(event.target.value)}
            placeholder='Ask a question about the workspace documents'
            rows={3}
          />
          <div className='flex justify-end'>
            <Button type='submit' disabled={askMutation.isPending || !question.trim()}>
              Ask
            </Button>
          </div>
        </form>
      </section>
    </div>
  );
}
