import { deleteUser, updateUser } from '@/features/users/api/data';
import { updateMemberSchema } from '@/features/users/schemas/user';
import { unauthorizedIfAnonymous } from '@/lib/api-auth';
import { jsonError } from '@/lib/server-api';
import { NextRequest, NextResponse } from 'next/server';

type Params = { params: Promise<{ id: string }> };

function parseUserId(value: string) {
  const id = Number(value);
  return Number.isInteger(id) && id > 0 ? id : null;
}

export async function PUT(request: NextRequest, { params }: Params) {
  try {
    const denied = await unauthorizedIfAnonymous();
    if (denied) return denied;

    const userId = parseUserId((await params).id);
    if (!userId) {
      return NextResponse.json({ detail: 'Invalid user id' }, { status: 400 });
    }

    const parsed = updateMemberSchema.safeParse(await request.json());
    if (!parsed.success) {
      return NextResponse.json(
        { detail: parsed.error.issues[0]?.message ?? 'Invalid role' },
        { status: 400 }
      );
    }

    return NextResponse.json(await updateUser(userId, parsed.data));
  } catch (error) {
    return jsonError(error, 'Unable to update the member role');
  }
}

export async function DELETE(_request: NextRequest, { params }: Params) {
  try {
    const denied = await unauthorizedIfAnonymous();
    if (denied) return denied;

    const userId = parseUserId((await params).id);
    if (!userId) {
      return NextResponse.json({ detail: 'Invalid user id' }, { status: 400 });
    }

    await deleteUser(userId);
    return new NextResponse(null, { status: 204 });
  } catch (error) {
    return jsonError(error, 'Unable to remove the member');
  }
}
