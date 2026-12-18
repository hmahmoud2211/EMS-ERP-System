import type { AppIconName } from '@/components';
import type { TranslationKey } from '@/localization';

import type { RevisionStatus } from '../api/salesApi';

/** Those whose terms and bill of quantities can change, as the API has them (D-126). */
export const EDITABLE: readonly RevisionStatus[] = ['draft', 'returned'];

/** Those that a new revision may follow. One in review is decided first, and one accepted is
 * changed by the contract's variations. */
export const REVISABLE: readonly RevisionStatus[] = [
  'approved',
  'rejected',
  'sent',
  'declined',
  'expired',
];

/** Those whose customer's answer may be written down: one given in time may come after expiry. */
export const ANSWERABLE: readonly RevisionStatus[] = ['sent', 'expired'];

/** What happens with the customer once a quotation is approved: it is sent, then answered. */
export type CustomerStep = 'send' | 'accept' | 'decline';
export const CUSTOMER_STEPS: readonly CustomerStep[] = ['send', 'accept', 'decline'];

export const STEP_LOOKS: Record<CustomerStep, { label: TranslationKey; icon: AppIconName }> = {
  send: { label: 'sales.actions.send', icon: 'email-fast-outline' },
  accept: { label: 'sales.actions.accept', icon: 'check-decagram-outline' },
  decline: { label: 'sales.actions.decline', icon: 'close-circle-outline' },
};

/** The steps that a revision in this status may take next. */
export function stepsAfter(status: RevisionStatus): CustomerStep[] {
  if (status === 'approved') return ['send'];
  return ANSWERABLE.includes(status) ? ['accept', 'decline'] : [];
}
