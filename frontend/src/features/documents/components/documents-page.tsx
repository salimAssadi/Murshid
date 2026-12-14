'use client';

import { useMutation, useQueryClient, useSuspenseQuery } from '@tanstack/react-query';
import { useRef } from 'react';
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
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow
} from '@/components/ui/table';
import { formatBytes } from '@/lib/utils';
import type { DocumentStatus } from '@/types/murshid';
import { documentQueries } from '../api/queries';
import { deleteDocument, reprocessDocument, uploadDocument } from '../api/service';

const statusVariant: Record<DocumentStatus, 'default' | 'secondary' | 'destructive' | 'outline'> = {
  ready: 'default',
  processing: 'secondary',
  queued: 'outline',
  failed: 'destructive'
};

export function DocumentsPage({ workspaceId }: { workspaceId: number }) {
  const inputRef = useRef<HTMLInputElement>(null);
  const queryClient = useQueryClient();
  const query = useSuspenseQuery(documentQueries.list(workspaceId));

  const invalidate = () =>
    queryClient.invalidateQueries({ queryKey: documentQueries.list(workspaceId).queryKey });

  const uploadMutation = useMutation({
    mutationFn: (file: File) => uploadDocument(workspaceId, file),
    onSuccess: async () => {
      await invalidate();
      toast.success('Document uploaded');
    },
    onError: (error) => {
      toast.error(error instanceof Error ? error.message : 'Unable to upload the document');
    }
  });

  const reprocessMutation = useMutation({
    mutationFn: (documentId: number) => reprocessDocument(workspaceId, documentId),
    onSuccess: async () => {
      await invalidate();
      toast.success('Reprocessing started');
    },
    onError: (error) => {
      toast.error(error instanceof Error ? error.message : 'Unable to reprocess the document');
    }
  });

  const deleteMutation = useMutation({
    mutationFn: (documentId: number) => deleteDocument(workspaceId, documentId),
    onSuccess: async () => {
      await invalidate();
      toast.success('Document deleted');
    },
    onError: (error) => {
      toast.error(error instanceof Error ? error.message : 'Unable to delete the document');
    }
  });

  const items = query.data?.items ?? [];

  return (
    <div className='flex flex-col gap-4'>
      <div className='flex flex-wrap items-center justify-between gap-3'>
        <p className='text-muted-foreground text-sm'>
          PDF, Markdown, and text files are extracted, chunked, and indexed for cited answers.
        </p>
        <div>
          <input
            ref={inputRef}
            type='file'
            accept='.pdf,.md,.txt,application/pdf,text/markdown,text/plain'
            className='sr-only'
            onChange={(event) => {
              const file = event.target.files?.[0];
              if (file) uploadMutation.mutate(file);
              event.target.value = '';
            }}
          />
          <Button
            onClick={() => inputRef.current?.click()}
            disabled={uploadMutation.isPending}
          >
            <Icons.upload />
            Upload document
          </Button>
        </div>
      </div>

      {items.length === 0 ? (
        <Empty className='border'>
          <EmptyHeader>
            <EmptyMedia variant='icon'>
              <Icons.page />
            </EmptyMedia>
            <EmptyTitle>No documents yet</EmptyTitle>
            <EmptyDescription>
              Upload a source file so Copilot can cite it in answers.
            </EmptyDescription>
          </EmptyHeader>
        </Empty>
      ) : (
        <Table>
          <TableHeader>
            <TableRow>
              <TableHead>File</TableHead>
              <TableHead>Status</TableHead>
              <TableHead>Chunks</TableHead>
              <TableHead>Size</TableHead>
              <TableHead className='text-right'>Actions</TableHead>
            </TableRow>
          </TableHeader>
          <TableBody>
            {items.map((item) => (
              <TableRow key={item.id}>
                <TableCell>
                  <div className='flex flex-col'>
                    <span className='font-medium'>{item.filename}</span>
                    {item.error_message && (
                      <span className='text-destructive text-xs'>{item.error_message}</span>
                    )}
                  </div>
                </TableCell>
                <TableCell>
                  <Badge variant={statusVariant[item.status]} className='capitalize'>
                    {item.status}
                  </Badge>
                </TableCell>
                <TableCell>{item.chunk_count}</TableCell>
                <TableCell>{formatBytes(item.size_bytes, { decimals: 1 })}</TableCell>
                <TableCell className='text-right'>
                  <div className='flex justify-end gap-2'>
                    <Button
                      variant='outline'
                      size='sm'
                      onClick={() => reprocessMutation.mutate(item.id)}
                    >
                      Reprocess
                    </Button>
                    <Button
                      variant='destructive'
                      size='sm'
                      onClick={() => deleteMutation.mutate(item.id)}
                    >
                      Delete
                    </Button>
                  </div>
                </TableCell>
              </TableRow>
            ))}
          </TableBody>
        </Table>
      )}
    </div>
  );
}
