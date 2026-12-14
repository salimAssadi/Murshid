export function getBackendUrl() {
  return (process.env.BACKEND_URL ?? 'http://127.0.0.1:8000').replace(/\/$/, '');
}

export function joinBackendPath(path: string) {
  const normalized = path.startsWith('/') ? path : `/${path}`;
  return `${getBackendUrl()}${normalized}`;
}
