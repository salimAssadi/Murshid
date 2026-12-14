import { delay } from '@/constants/mock-api';
import { BarGraph } from '@/features/overview/components/bar-graph';
import { requireUser } from '@/lib/session';

export default async function BarStats() {
  await requireUser();
  await delay(1000);

  return <BarGraph />;
}
