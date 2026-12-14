import { delay } from '@/constants/mock-api';
import { RecentSales } from '@/features/overview/components/recent-sales';
import { requireUser } from '@/lib/session';

export default async function Sales() {
  await requireUser();
  await delay(3000);
  return <RecentSales />;
}
