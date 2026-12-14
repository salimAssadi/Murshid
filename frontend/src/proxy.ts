import { NextResponse } from 'next/server';
import type { NextRequest } from 'next/server';

import { TOKEN_COOKIE } from '@/lib/cookies';
import { getSafeNextPath } from '@/lib/safe-next';

const AUTH_PATHS = ['/auth/sign-in', '/auth/sign-up'];
const PUBLIC_API_PATHS = ['/api/auth/login', '/api/auth/register', '/api/auth/logout'];

/**
 * Optimistic auth only. Proxy runs on every matched request, including
 * prefetches, so it reads the cookie and never calls FastAPI.
 * Route handlers and the DAL perform the secure `/auth/me` check.
 */
export function proxy(request: NextRequest) {
  const { pathname } = request.nextUrl;
  const token = request.cookies.get(TOKEN_COOKIE)?.value;
  const isDashboard = pathname === '/dashboard' || pathname.startsWith('/dashboard/');
  const isAuthPage = AUTH_PATHS.some((path) => pathname === path || pathname.startsWith(`${path}/`));
  const isApi = pathname.startsWith('/api/');
  const isPublicApi = PUBLIC_API_PATHS.includes(pathname);

  if (isApi && !isPublicApi && !token) {
    return NextResponse.json({ detail: 'Not authenticated' }, { status: 401 });
  }

  if (isDashboard && !token) {
    const url = request.nextUrl.clone();
    url.pathname = '/auth/sign-in';
    url.searchParams.set('next', getSafeNextPath(pathname));
    return NextResponse.redirect(url);
  }

  if (isAuthPage && token) {
    const url = request.nextUrl.clone();
    url.pathname = '/dashboard/overview';
    url.search = '';
    return NextResponse.redirect(url);
  }

  if (pathname === '/' && !token) {
    const url = request.nextUrl.clone();
    url.pathname = '/auth/sign-in';
    return NextResponse.redirect(url);
  }

  return NextResponse.next();
}

export const config = {
  matcher: [
    '/((?!_next|[^?]*\\.(?:html?|css|js(?!on)|jpe?g|webp|png|gif|svg|ttf|woff2?|ico|csv|docx?|xlsx?|zip|webmanifest)).*)',
    '/(api|trpc)(.*)'
  ]
};
