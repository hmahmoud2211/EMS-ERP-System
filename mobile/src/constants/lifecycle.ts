import type { AppIconName } from './icons';
import type { StatusTone } from '@/theme';

interface LifecycleLook {
  tone: StatusTone;
  icon: AppIconName;
}

/**
 * The statuses records go through, with their tone and icon (DESIGN_SYSTEM §3.4). Each has its
 * label under `lifecycle.<status>`.
 */
export const LIFECYCLE = {
  draft: { tone: 'neutral', icon: 'pencil-outline' },
  pending: { tone: 'warning', icon: 'clock-outline' },
  in_review: { tone: 'warning', icon: 'clock-outline' },
  approved: { tone: 'success', icon: 'check-circle-outline' },
  rejected: { tone: 'danger', icon: 'close-circle-outline' },
  returned: { tone: 'warning', icon: 'undo-variant' },
  cancelled: { tone: 'neutral', icon: 'cancel' },
  skipped: { tone: 'neutral', icon: 'cancel' },
  overdue: { tone: 'danger', icon: 'alert-circle-outline' },
  archived: { tone: 'neutral', icon: 'archive-outline' },
  published: { tone: 'success', icon: 'check-all' },
  retired: { tone: 'neutral', icon: 'history' },
  posted: { tone: 'accent', icon: 'book-check-outline' },
  reversed: { tone: 'neutral', icon: 'backup-restore' },
  running: { tone: 'success', icon: 'play-circle-outline' },
  upcoming: { tone: 'info', icon: 'clock-outline' },
  ended: { tone: 'neutral', icon: 'history' },
  open: { tone: 'success', icon: 'lock-open-outline' },
  locked: { tone: 'neutral', icon: 'lock-outline' },
  closed: { tone: 'neutral', icon: 'archive-outline' },
  in_progress: { tone: 'info', icon: 'update' },
  todo: { tone: 'neutral', icon: 'checkbox-blank-outline' },
  blocked: { tone: 'danger', icon: 'alert-circle-outline' },
  done: { tone: 'success', icon: 'check-circle-outline' },
  declined: { tone: 'danger', icon: 'close-circle-outline' },
  withdrawn: { tone: 'neutral', icon: 'undo-variant' },
  new: { tone: 'info', icon: 'star-outline' },
  contacted: { tone: 'warning', icon: 'phone-outline' },
  qualified: { tone: 'success', icon: 'check-circle-outline' },
  disqualified: { tone: 'neutral', icon: 'close-circle-outline' },
  planned: { tone: 'info', icon: 'calendar-clock-outline' },
  sent: { tone: 'info', icon: 'send-outline' },
  submitted: { tone: 'info', icon: 'send-check-outline' },
  awarded: { tone: 'success', icon: 'trophy-outline' },
  lost: { tone: 'danger', icon: 'close-circle-outline' },
  accepted: { tone: 'success', icon: 'check-decagram-outline' },
  expired: { tone: 'neutral', icon: 'timer-sand-complete' },
  superseded: { tone: 'neutral', icon: 'file-replace-outline' },
  active: { tone: 'success', icon: 'play-circle-outline' },
  planning: { tone: 'info', icon: 'clipboard-text-outline' },
  on_hold: { tone: 'warning', icon: 'pause-circle-outline' },
  completed: { tone: 'success', icon: 'check-all' },
  terminated: { tone: 'danger', icon: 'cancel' },
  consumed: { tone: 'success', icon: 'check-all' },
  released: { tone: 'neutral', icon: 'archive-outline' },
  partially_received: { tone: 'warning', icon: 'truck-outline' },
  received: { tone: 'success', icon: 'package-variant-closed' },
  billed: { tone: 'success', icon: 'check-all' },
  matched: { tone: 'success', icon: 'check-circle-outline' },
  exception: { tone: 'warning', icon: 'alert-circle-outline' },
} as const satisfies Record<string, LifecycleLook>;

export type LifecycleStatus = keyof typeof LIFECYCLE;

export function isLifecycleStatus(status: string): status is LifecycleStatus {
  return Object.prototype.hasOwnProperty.call(LIFECYCLE, status);
}

/** The tone and icon of a status; one this app doesn't know yet is neutral. */
export function lifecycleLook(status: string): LifecycleLook {
  return isLifecycleStatus(status)
    ? LIFECYCLE[status]
    : { tone: 'neutral', icon: 'help-circle-outline' };
}
