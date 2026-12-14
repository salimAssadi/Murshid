export class ApiError extends Error {
  status: number;
  code?: string;

  constructor(message: string, status: number, code?: string) {
    super(message);
    this.name = 'ApiError';
    this.status = status;
    this.code = code;
  }
}

export function readErrorMessage(payload: unknown, fallback: string) {
  if (!payload || typeof payload !== 'object') return fallback;
  const data = payload as { detail?: unknown; message?: unknown };
  if (typeof data.detail === 'string') return data.detail;
  if (Array.isArray(data.detail) && data.detail[0] && typeof data.detail[0] === 'object') {
    const first = data.detail[0] as { msg?: unknown };
    if (typeof first.msg === 'string') return first.msg;
  }
  if (typeof data.message === 'string') return data.message;
  return fallback;
}
