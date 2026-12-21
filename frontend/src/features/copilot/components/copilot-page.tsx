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
import type { ChatMessage, Citation, PendingApproval } from '@/types/murshid';
import { copilotQueries } from '../api/queries';
import { askQuestion, createConversation, decideApproval } from '../api/service';
import { AssistantAnswer } from './assistant-answer';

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
        snippet: citation.snippet,
        score: citation.score ?? null,
        dense_score: citation.dense_score ?? null,
        sparse_score: citation.sparse_score ?? null
      }
    ];
  });
}

function asPendingApproval(message: ChatMessage): PendingApproval | null {
  const raw = message.pending_approval;
  if (!raw || typeof raw !== 'object') return null;
  if (typeof raw.id !== 'number' || typeof raw.tool_name !== 'string') return null;
  return raw;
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

  const approvalMutation = useMutation({
    mutationFn: ({
      approvalId,
      decision
    }: {
      approvalId: number;
      decision: 'approve' | 'reject';
    }) => decideApproval(workspaceId, approvalId, decision),
    onSuccess: async (result) => {
      toast.success(result.status === 'approved' ? 'Action approved' : 'Action rejected');
      if (selectedId) {
        await queryClient.invalidateQueries({
          queryKey: copilotQueries.messages(workspaceId, selectedId).queryKey
        });
      }
    },
    onError: (error) => {
      toast.error(error instanceof Error ? error.message : 'Unable to record the decision');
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
                Ask Murshid a question to start the first conversation.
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
            Chat with Murshid about this workspace. Document answers include sources you can inspect.
            Sensitive actions wait for your approval.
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
                  <EmptyTitle>Talk to Murshid</EmptyTitle>
                  <EmptyDescription>
                    Ask a question about this workspace, its documents, or a task that needs your
                    approval.
                  </EmptyDescription>
                </EmptyHeader>
              </Empty>
            ) : (
              messages.map((message) => {
                const citations = asCitations(message);
                const pending = asPendingApproval(message);
                const mine = message.role === 'user';
                const refused = Boolean(message.refused);
                return (
                  <article
                    key={message.id}
                    className={cn(
                      'max-w-3xl rounded-xl px-4 py-3 text-sm',
                      mine ? 'bg-primary text-primary-foreground ml-auto' : 'bg-muted'
                    )}
                  >
                    {!mine && (refused || message.step_limit_reached || pending) ? (
                      <div className='mb-2 flex flex-wrap gap-2'>
                        {refused ? (
                          <Badge variant='outline'>Refused — insufficient evidence</Badge>
                        ) : null}
                        {message.step_limit_reached ? (
                          <Badge variant='outline'>Step limit reached</Badge>
                        ) : null}
                        {pending ? <Badge variant='outline'>Waiting for approval</Badge> : null}
                      </div>
                    ) : null}
                    {mine ? (
                      <p dir='auto' className='whitespace-pre-wrap'>
                        {message.content}
                      </p>
                    ) : (
                      <AssistantAnswer content={message.content} citations={citations} />
                    )}
                    {!mine && pending && pending.status === 'pending' ? (
                      <div className='mt-3 flex flex-wrap gap-2'>
                        <Button
                          size='sm'
                          onClick={() =>
                            approvalMutation.mutate({
                              approvalId: pending.id,
                              decision: 'approve'
                            })
                          }
                          disabled={approvalMutation.isPending}
                        >
                          Approve {pending.tool_name}
                        </Button>
                        <Button
                          size='sm'
                          variant='outline'
                          onClick={() =>
                            approvalMutation.mutate({
                              approvalId: pending.id,
                              decision: 'reject'
                            })
                          }
                          disabled={approvalMutation.isPending}
                        >
                          Reject
                        </Button>
                      </div>
                    ) : null}
                  </article>
                );
              })
            )}
            {askMutation.isPending ? (
              <article className='bg-muted max-w-3xl rounded-xl px-4 py-3 text-sm'>
                <p className='text-muted-foreground'>يعمل مرشد على ردك…</p>
              </article>
            ) : null}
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
            placeholder='Ask Murshid about this workspace'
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
