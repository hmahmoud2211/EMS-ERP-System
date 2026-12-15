import { useLifecycleLabel } from '@/hooks/useLifecycleLabel';

import { isLifecycleStatus, LIFECYCLE } from '@/constants/lifecycle';

import { StatusBadge } from './StatusBadge';

export interface LifecycleBadgeProps {
  /** A record's status as the API sends it, such as `in_review`. */
  status: string;
}

/**
 * Where a record stands, such as "In review" or "Approved" (DESIGN_SYSTEM §3.4). A status this
 * app doesn't know yet is shown as it came, in the neutral tone.
 */
export function LifecycleBadge({ status }: LifecycleBadgeProps) {
  const label = useLifecycleLabel();
  const look = isLifecycleStatus(status)
    ? LIFECYCLE[status]
    : ({ tone: 'neutral', icon: 'help-circle-outline' } as const);
  return <StatusBadge label={label(status)} tone={look.tone} icon={look.icon} />;
}
