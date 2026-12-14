const DEFAULT_NEXT_PATH = '/dashboard/overview';

/**
 * Open-redirect guard for `?next=`.
 * Only in-app dashboard paths are accepted, so a crafted query cannot send
 * the browser to another origin after sign-in.
 */
export function getSafeNextPath(next: string | null | undefined, fallback = DEFAULT_NEXT_PATH) {
  if (!next) return fallback;
  if (!next.startsWith('/dashboard')) return fallback;
  if (next.startsWith('//') || next.includes('\\') || next.includes('://')) return fallback;
  return next;
}
