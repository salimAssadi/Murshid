'use client';

import { useMutation, useQueryClient, useSuspenseQuery } from '@tanstack/react-query';
import { toast } from 'sonner';

import { Badge } from '@/components/ui/badge';
import { FieldGroup } from '@/components/ui/field';
import { useAppForm } from '@/lib/form';
import type { LlmProvider, WorkspaceLlmSettings } from '@/types/murshid';
import { llmQueries } from '../api/queries';
import { updateWorkspaceLlmSettings } from '../api/service';
import { llmSettingsSchema } from '../schemas/settings';

function withCurrentModel(
  options: { value: string; label: string }[],
  current: string
): { value: string; label: string }[] {
  if (!current || options.some((item) => item.value === current)) {
    return options;
  }
  return [{ value: current, label: current }, ...options];
}

type SavePayload = {
  llm_model: string;
  embedding_model: string;
  embedding_dimensions: number;
  rag_top_k: number;
  api_base: string | null;
  api_key?: string;
};

export function LlmSettingsForm({ workspaceId }: { workspaceId: number }) {
  const queryClient = useQueryClient();
  const settingsQuery = useSuspenseQuery(llmQueries.settings(workspaceId));
  const providersQuery = useSuspenseQuery(llmQueries.providers());
  const chatModelsQuery = useSuspenseQuery(llmQueries.models('chat'));
  const embeddingModelsQuery = useSuspenseQuery(llmQueries.models('embedding'));

  const mutation = useMutation({
    mutationFn: (payload: SavePayload) => updateWorkspaceLlmSettings(workspaceId, payload),
    onSuccess: async () => {
      await queryClient.invalidateQueries({
        queryKey: llmQueries.settings(workspaceId).queryKey
      });
      toast.success('Model settings saved');
    },
    onError: (error) => {
      toast.error(error instanceof Error ? error.message : 'Unable to save model settings');
    }
  });

  const settings = settingsQuery.data;
  const chatOptions = withCurrentModel(
    chatModelsQuery.data.map((item) => ({
      value: item.model,
      label: item.model
    })),
    settings.llm_model
  );
  const embeddingOptions = withCurrentModel(
    embeddingModelsQuery.data.map((item) => ({
      value: item.model,
      label: item.model
    })),
    settings.embedding_model
  );

  return (
    <LlmSettingsFields
      settings={settings}
      chatOptions={chatOptions}
      embeddingOptions={embeddingOptions}
      providers={providersQuery.data}
      pending={mutation.isPending}
      onSave={(value) => mutation.mutateAsync(value)}
    />
  );
}

function LlmSettingsFields({
  settings,
  chatOptions,
  embeddingOptions,
  providers,
  pending,
  onSave
}: {
  settings: WorkspaceLlmSettings;
  chatOptions: { value: string; label: string }[];
  embeddingOptions: { value: string; label: string }[];
  providers: LlmProvider[];
  pending: boolean;
  onSave: (value: SavePayload) => Promise<unknown>;
}) {
  const form = useAppForm({
    defaultValues: {
      llm_model: settings.llm_model,
      embedding_model: settings.embedding_model,
      embedding_dimensions: settings.embedding_dimensions,
      rag_top_k: settings.rag_top_k,
      api_base: settings.api_base ?? '',
      api_key: ''
    },
    validators: { onSubmit: llmSettingsSchema },
    onSubmit: async ({ value }) => {
      await onSave({
        llm_model: value.llm_model,
        embedding_model: value.embedding_model,
        embedding_dimensions: value.embedding_dimensions,
        rag_top_k: value.rag_top_k,
        api_base: value.api_base || null,
        ...(value.api_key ? { api_key: value.api_key } : {})
      });
    }
  });

  return (
    <form
      className='flex flex-col gap-6'
      noValidate
      onSubmit={(event) => {
        event.preventDefault();
        event.stopPropagation();
        void form.handleSubmit();
      }}
    >
      <div className='flex flex-wrap gap-2'>
        <Badge variant='outline'>Source: {settings.source}</Badge>
        <Badge variant='outline'>Chat: {settings.chat_provider}</Badge>
        <Badge variant='outline'>Embeddings: {settings.embedding_provider}</Badge>
        {settings.mock_mode && <Badge>Mock mode</Badge>}
        {settings.has_api_key && <Badge variant='secondary'>Workspace key stored</Badge>}
      </div>

      <FieldGroup>
        <form.AppField
          name='llm_model'
          children={(field) => (
            <field.SelectField
              label='Chat model'
              required
              options={
                chatOptions.length > 0
                  ? chatOptions
                  : [{ value: settings.llm_model, label: settings.llm_model }]
              }
            />
          )}
        />
        <form.AppField
          name='embedding_model'
          children={(field) => (
            <field.SelectField
              label='Embedding model'
              required
              options={
                embeddingOptions.length > 0
                  ? embeddingOptions
                  : [{ value: settings.embedding_model, label: settings.embedding_model }]
              }
            />
          )}
        />
        <form.AppField
          name='embedding_dimensions'
          children={(field) => (
            <field.TextField label='Embedding dimensions' type='number' required />
          )}
        />
        <form.AppField
          name='rag_top_k'
          children={(field) => <field.TextField label='RAG top K' type='number' required />}
        />
        <form.AppField
          name='api_base'
          children={(field) => (
            <field.TextField
              label='API base'
              description='Optional OpenAI-compatible or LiteLLM proxy URL for this workspace.'
            />
          )}
        />
        <form.AppField
          name='api_key'
          children={(field) => (
            <field.TextField
              label='API key'
              type='password'
              autoComplete='off'
              description='Leave blank to keep the current key. The saved value is never returned to the browser.'
            />
          )}
        />
      </FieldGroup>

      {providers.length > 0 && (
        <p className='text-muted-foreground text-sm'>
          Available providers: {providers.map((item) => item.display_name).join(', ')}.
        </p>
      )}

      <form.AppForm>
        <form.SubmitButton disabled={pending}>Save model settings</form.SubmitButton>
      </form.AppForm>
    </form>
  );
}
