'use client';

import { useMutation, useQuery, useQueryClient, useSuspenseQuery } from '@tanstack/react-query';
import { useState } from 'react';

import { Button } from '@/components/ui/button';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { listMembers } from '@/features/workspaces/api/service';
import { usageQueries } from '../api/queries';
import { updateWorkspaceBudget } from '../api/service';

function money(value: number | null) {
  if (value === null) return 'Not set';
  return `$${value.toFixed(4)}`;
}

export function UsagePage({
  workspaceId,
  userId
}: {
  workspaceId: number;
  userId: number;
}) {
  const queryClient = useQueryClient();
  const usage = useSuspenseQuery(usageQueries.report(workspaceId));
  const members = useQuery({
    queryKey: ['workspaces', workspaceId, 'members'],
    queryFn: () => listMembers(workspaceId)
  });
  const isAdmin = members.data?.some((member) => member.user_id === userId && member.role === 'admin');
  const [budget, setBudget] = useState('');
  const save = useMutation({
    mutationFn: (dailyBudget: number | null) =>
      updateWorkspaceBudget(workspaceId, { daily_budget_usd: dailyBudget }),
    onSuccess: async () => {
      await queryClient.invalidateQueries({ queryKey: usageQueries.report(workspaceId).queryKey });
    }
  });

  const report = usage.data;

  return (
    <div className='grid gap-4 md:grid-cols-2'>
      <Card>
        <CardHeader>
          <CardTitle>Today</CardTitle>
          <CardDescription>UTC day totals for this workspace.</CardDescription>
        </CardHeader>
        <CardContent className='grid gap-2 text-sm'>
          <p>Prompt tokens: {report.prompt_tokens}</p>
          <p>Completion tokens: {report.completion_tokens}</p>
          <p>Total tokens: {report.total_tokens}</p>
          <p>Latency: {report.latency_ms} ms</p>
          <p>
            Estimated cost:{' '}
            {report.price_configured ? money(report.estimated_cost_usd) : 'Not set'}
          </p>
          <p>Budget: {money(report.daily_budget_usd)}</p>
          <p>Remaining: {money(report.remaining_usd)}</p>
          {report.price_configured ? null : (
            <p>Model price is not configured.</p>
          )}
          <p className='text-muted-foreground'>{report.note}</p>
        </CardContent>
      </Card>

      {isAdmin ? (
        <Card>
          <CardHeader>
            <CardTitle>Daily budget</CardTitle>
            <CardDescription>Leave empty and clear to remove the limit.</CardDescription>
          </CardHeader>
          <CardContent className='grid gap-3'>
            <div className='grid gap-2'>
              <Label htmlFor='daily-budget'>USD per UTC day</Label>
              <Input
                id='daily-budget'
                inputMode='decimal'
                value={budget}
                onChange={(event) => setBudget(event.target.value)}
                placeholder={report.daily_budget_usd?.toString() ?? 'No limit'}
              />
            </div>
            <div className='flex gap-2'>
              <Button
                type='button'
                disabled={save.isPending || budget.trim() === ''}
                onClick={() => save.mutate(Number(budget))}
              >
                Save budget
              </Button>
              <Button
                type='button'
                variant='outline'
                disabled={save.isPending}
                onClick={() => save.mutate(null)}
              >
                Clear budget
              </Button>
            </div>
            {save.isError ? (
              <p className='text-destructive text-sm'>Unable to save the budget.</p>
            ) : null}
          </CardContent>
        </Card>
      ) : null}
    </div>
  );
}
