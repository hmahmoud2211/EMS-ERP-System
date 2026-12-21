import type { AppIconName } from '@/components';
import type { TranslationKey } from '@/localization';

import type { DeadlineKind, TenderKind } from '../api/tendersApi';

export const KIND_LABELS: Record<TenderKind, TranslationKey> = {
  rfq: 'tenders.kinds.rfq',
  rfp: 'tenders.kinds.rfp',
  public_tender: 'tenders.kinds.public_tender',
  private_tender: 'tenders.kinds.private_tender',
};
export const TENDER_KINDS = Object.keys(KIND_LABELS) as TenderKind[];

export const DEADLINE_LOOKS: Record<DeadlineKind, { label: TranslationKey; icon: AppIconName }> = {
  site_visit: { label: 'tenders.deadlines.kinds.site_visit', icon: 'map-marker-outline' },
  clarifications: {
    label: 'tenders.deadlines.kinds.clarifications',
    icon: 'help-circle-outline',
  },
  submission: { label: 'tenders.deadlines.kinds.submission', icon: 'send-check-outline' },
  bid_opening: { label: 'tenders.deadlines.kinds.bid_opening', icon: 'gavel' },
  other: { label: 'tenders.deadlines.kinds.other', icon: 'calendar-clock-outline' },
};
/** Those a user adds: the submission deadline is the tender's own. */
export const ADDED_KINDS: readonly DeadlineKind[] = [
  'site_visit',
  'clarifications',
  'bid_opening',
  'other',
];

/** What becomes of a tender, besides handing it in: each with a page of its own. */
export type Outcome = 'award' | 'lose' | 'decline' | 'cancel';
export const OUTCOMES: readonly Outcome[] = ['award', 'lose', 'decline', 'cancel'];

export const OUTCOME_LOOKS: Record<Outcome, { label: TranslationKey; icon: AppIconName }> = {
  award: { label: 'tenders.actions.award', icon: 'trophy-outline' },
  lose: { label: 'tenders.actions.lose', icon: 'close-circle-outline' },
  decline: { label: 'tenders.actions.decline', icon: 'account-cancel-outline' },
  cancel: { label: 'tenders.actions.cancel', icon: 'cancel' },
};

/** The outcomes a tender in this status may still come to. */
export function outcomesAfter(status: string): Outcome[] {
  if (status === 'open') return ['decline', 'cancel'];
  return status === 'submitted' ? ['award', 'lose', 'cancel'] : [];
}
