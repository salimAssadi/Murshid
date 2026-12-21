export type User = {
  id: number;
  email: string;
  full_name: string;
  is_active: boolean;
  created_at: string;
};

export type TokenResponse = {
  access_token: string;
  token_type: string;
  user: User;
};

export type Workspace = {
  id: number;
  name: string;
  owner_id: number;
  created_at: string;
};

export type WorkspaceMember = {
  id: number;
  workspace_id: number;
  user_id: number;
  role: 'admin' | 'manager' | 'member';
  created_at: string;
  email?: string | null;
  full_name?: string | null;
};

export type DocumentStatus = 'queued' | 'processing' | 'ready' | 'failed';

export type DocumentItem = {
  id: number;
  workspace_id: number;
  uploaded_by: number;
  filename: string;
  content_type: string;
  size_bytes: number;
  status: DocumentStatus;
  error_message: string | null;
  chunk_count: number;
  created_at: string;
  updated_at: string;
};

export type DocumentListResponse = {
  items: DocumentItem[];
};

export type Conversation = {
  id: number;
  workspace_id: number;
  user_id: number;
  title: string;
  created_at: string;
  updated_at: string;
};

export type Citation = {
  chunk_id: number;
  document_id: number;
  filename: string;
  page_number: number | null;
  snippet: string;
  score?: number | null;
  dense_score?: number | null;
  sparse_score?: number | null;
};

export type RetrievalCandidate = {
  chunk_id: number;
  document_id: number;
  filename: string;
  page_number: number | null;
  snippet: string;
  dense_score: number | null;
  sparse_score: number | null;
  rrf_score: number;
  rerank_score: number;
  lexical_overlap: number;
};

export type RetrievalTrace = {
  original_query: string;
  rewritten_query: string;
  decision: string;
  candidates: RetrievalCandidate[];
};

export type ToolTraceItem = {
  name: string;
  arguments?: Record<string, unknown> | null;
  workspace_id?: number | null;
  ok?: boolean | null;
  content?: string | null;
};

export type PendingApproval = {
  id: number;
  tool_name: string;
  status: string;
  payload?: Record<string, unknown> | null;
};

export type ChatMessage = {
  id: number;
  conversation_id: number;
  role: string;
  content: string;
  citations: Citation[] | Record<string, unknown>[] | null;
  refused?: boolean;
  retrieval_trace?: RetrievalTrace | Record<string, unknown> | null;
  route?: string | null;
  tool_trace?: ToolTraceItem[] | null;
  pending_approval?: PendingApproval | null;
  step_limit_reached?: boolean;
  model: string | null;
  prompt_tokens: number | null;
  completion_tokens: number | null;
  total_tokens: number | null;
  latency_ms: number | null;
  created_at: string;
};

export type AskResponse = {
  conversation_id: number;
  message: ChatMessage;
  citations: Citation[];
  refused: boolean;
  retrieval: RetrievalTrace | null;
  route?: string | null;
  tool_trace?: ToolTraceItem[];
  pending_approval?: PendingApproval | null;
  step_limit_reached?: boolean;
};

export type ApprovalDecision = {
  id: number;
  status: string;
  tool_name: string;
};

export type WorkspaceLlmSettings = {
  workspace_id: number;
  llm_model: string;
  embedding_model: string;
  embedding_dimensions: number;
  rag_top_k: number;
  mock_mode: boolean;
  source: string;
  chat_provider: string;
  embedding_provider: string;
  api_base: string | null;
  has_api_key: boolean;
  resolved_env_key: string | null;
};

export type LlmProvider = {
  id: string;
  display_name: string;
  litellm_prefix: string | null;
  env_key: string | null;
  env_api_base_key: string | null;
  chat_models: string[];
  embedding_models: string[];
  requires_api_base: boolean;
  supports_custom_api_base: boolean;
  docs_url: string | null;
  notes: string;
};

export type LlmModel = {
  model: string;
  provider_id: string;
  kind: string;
};

export type SessionSnapshot = {
  user: User;
  workspace: Workspace | null;
  workspaces: Workspace[];
};
