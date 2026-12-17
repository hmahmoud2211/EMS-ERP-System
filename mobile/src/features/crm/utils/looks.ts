import type { AppIconName } from '@/components';
import type { StatusTone } from '@/theme';

import type { ActivityKind } from '../api/crmApi';
import type { StageOutcome } from '../api/setUpApi';

/** Each kind of activity with its icon, in the order a form offers them. */
export const ACTIVITY_ICONS: Record<ActivityKind, AppIconName> = {
  call: 'phone-outline',
  meeting: 'account-group-outline',
  visit: 'map-marker-outline',
  email: 'email-outline',
  follow_up: 'update',
  note: 'comment-text-outline',
};

export const ACTIVITY_KINDS = Object.keys(ACTIVITY_ICONS) as ActivityKind[];

/** What a stage means, whatever an organization calls it. */
export const OUTCOME_LOOKS: Record<StageOutcome, { tone: StatusTone; icon: AppIconName }> = {
  open: { tone: 'info', icon: 'bullseye-arrow' },
  won: { tone: 'success', icon: 'trophy-outline' },
  lost: { tone: 'danger', icon: 'close-circle-outline' },
};

export const OUTCOMES = Object.keys(OUTCOME_LOOKS) as StageOutcome[];
