import { LifecycleBadge, ListItem } from '@/components';

import type { LeadText } from '../hooks/useLeadRow';

/** A lead in a list, with where it stands. */
export function LeadRow({ item: { status, ...row } }: { item: LeadText }) {
  return <ListItem {...row} trailing={<LifecycleBadge status={status} />} />;
}
