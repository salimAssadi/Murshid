import { createUser, getUsers } from '@/features/users/api/data';
import { addMemberSchema } from '@/features/users/schemas/user';
import { unauthorizedIfAnonymous } from '@/lib/api-auth';
import { jsonError } from '@/lib/server-api';
import { NextRequest, NextResponse } from 'next/server';

export async function GET(request: NextRequest) {
  try {
    const denied = await unauthorizedIfAnonymous();
    if (denied) return denied;

    const { searchParams } = request.nextUrl;
    const page = Number(searchParams.get('page') ?? 1);
    const limit = Number(searchParams.get('limit') ?? 10);

    const data = await getUsers({
      page: Number.isInteger(page) && page > 0 ? page : 1,
      limit: Number.isInteger(limit) && limit > 0 ? limit : 10,
      roles: searchParams.get('roles') ?? undefined,
      search: searchParams.get('search') ?? undefined,
      sort: searchParams.get('sort') ?? undefined
    });

    return NextResponse.json(data);
  } catch (error) {
    return jsonError(error, 'Unable to load workspace members');
  }
}

export async function POST(request: NextRequest) {
  try {
    const denied = await unauthorizedIfAnonymous();
    if (denied) return denied;

    const parsed = addMemberSchema.safeParse(await request.json());
    if (!parsed.success) {
      return NextResponse.json(
        { detail: parsed.error.issues[0]?.message ?? 'Invalid member payload' },
        { status: 400 }
      );
    }

    return NextResponse.json(await createUser(parsed.data), { status: 201 });
  } catch (error) {
    return jsonError(error, 'Unable to add the member');
  }
}
