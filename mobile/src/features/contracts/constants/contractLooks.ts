import type { AppIconName } from '@/components';
import type { TranslationKey } from '@/localization';

import type { ContractStatus, GuaranteeKind, VariationStatus } from '../api/contractsApi';

/** Those whose terms and milestones change, as the API has them (D-130). */
export const EDITABLE: readonly ContractStatus[] = ['draft', 'returned'];

/** Those whose guarantees still matter: they are added and changed while it is neither rejected
 * nor terminated. */
export const GUARANTEED: readonly ContractStatus[] = [
  'draft',
  'in_review',
  'returned',
  'approved',
  'active',
  'completed',
];

/** What happens to an approved contract: it is signed, carried out, or terminated. */
export type ContractStep = 'sign' | 'complete' | 'terminate';
export const CONTRACT_STEPS: readonly ContractStep[] = ['sign', 'complete', 'terminate'];

export const STEP_LOOKS: Record<
  ContractStep,
  { label: TranslationKey; icon: AppIconName; done: TranslationKey }
> = {
  sign: { label: 'contracts.actions.sign', icon: 'file-sign', done: 'contracts.done.signed' },
  complete: {
    label: 'contracts.actions.complete',
    icon: 'check-all',
    done: 'contracts.done.completed',
  },
  terminate: {
    label: 'contracts.actions.terminate',
    icon: 'cancel',
    done: 'contracts.done.terminated',
  },
};

/** The steps that a contract in this status may take next. */
export function stepsAfter(status: ContractStatus): ContractStep[] {
  if (status === 'approved') return ['sign', 'terminate'];
  return status === 'active' ? ['complete', 'terminate'] : [];
}

export const GUARANTEE_KIND_LABELS: Record<GuaranteeKind, TranslationKey> = {
  advance_payment: 'contracts.guarantees.kinds.advance_payment',
  performance: 'contracts.guarantees.kinds.performance',
  retention: 'contracts.guarantees.kinds.retention',
  warranty: 'contracts.guarantees.kinds.warranty',
  other: 'contracts.guarantees.kinds.other',
};
export const GUARANTEE_KINDS = Object.keys(GUARANTEE_KIND_LABELS) as GuaranteeKind[];

/** A variation's own text and figures change while it is one of these. */
export const VARIATION_EDITABLE: readonly VariationStatus[] = ['draft', 'returned'];

/** The customer's answer to a variation approved internally. */
export type VariationAnswer = 'accept' | 'decline';
export const VARIATION_ANSWERS: readonly VariationAnswer[] = ['accept', 'decline'];

export const ANSWER_LOOKS: Record<
  VariationAnswer,
  { label: TranslationKey; icon: AppIconName; done: TranslationKey }
> = {
  accept: {
    label: 'contracts.variations.actions.accept',
    icon: 'check-decagram-outline',
    done: 'contracts.variations.done.accepted',
  },
  decline: {
    label: 'contracts.variations.actions.decline',
    icon: 'close-circle-outline',
    done: 'contracts.variations.done.declined',
  },
};
