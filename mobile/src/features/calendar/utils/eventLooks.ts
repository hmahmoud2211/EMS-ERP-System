import type { AppIconName } from '@/components';
import type { StatusTone } from '@/theme';

import type { AttendeeResponse, EventType } from '../api/calendarApi';

export const EVENT_ICONS: Record<EventType, AppIconName> = {
  company: 'domain',
  department: 'sitemap-outline',
  meeting: 'account-multiple-outline',
  deadline: 'flag-outline',
};

/** An answer to an invitation, labelled under `calendar.responses.<response>`. */
export const RESPONSE_LOOKS: Record<AttendeeResponse, { tone: StatusTone; icon: AppIconName }> = {
  pending: { tone: 'neutral', icon: 'clock-outline' },
  accepted: { tone: 'success', icon: 'check-circle-outline' },
  declined: { tone: 'danger', icon: 'close-circle-outline' },
};
