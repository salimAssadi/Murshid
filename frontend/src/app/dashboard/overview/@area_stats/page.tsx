import { delay } from '@/constants/mock-api';
import { AreaGraph } from '@/features/overview/components/area-graph';
import { requireUser } from '@/lib/session';

export default async function AreaStats() {
  await requireUser();
  await delay(2000);
  return <AreaGraph />;
}
