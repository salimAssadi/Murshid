export type UsageReport = {
  prompt_tokens: number;
  completion_tokens: number;
  total_tokens: number;
  latency_ms: number;
  estimated_cost_usd: number;
  daily_budget_usd: number | null;
  remaining_usd: number | null;
  price_configured: boolean;
  note: string;
};

export type BudgetUpdatePayload = {
  daily_budget_usd: number | null;
};
