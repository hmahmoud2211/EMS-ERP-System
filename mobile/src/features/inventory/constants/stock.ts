import type { AppIconName } from '@/components';
import type { StatusTone } from '@/theme';

import type { AdjustmentReason } from '../api/stockControlApi';
import type { MoveKind, SerialStatus } from '../api/stockApi';

export const MOVE_KINDS = [
  'receipt',
  'issue',
  'transfer',
  'return',
  'adjustment',
  'supplier_return',
] as const satisfies readonly MoveKind[];

export const MOVE_ICONS: Record<MoveKind, AppIconName> = {
  receipt: 'arrow-down',
  issue: 'arrow-up',
  transfer: 'swap-horizontal',
  return: 'undo-variant',
  adjustment: 'plus-minus-variant',
  supplier_return: 'archive-arrow-up-outline',
};

/** What a form records at once; a return begins at its issue. */
export const NEW_OPERATIONS = ['receipt', 'issue', 'transfer'] as const;
export type NewOperation = (typeof NEW_OPERATIONS)[number];
export const isNewOperation = (kind: unknown): kind is NewOperation =>
  NEW_OPERATIONS.some((each) => each === kind);

export const SERIAL_STATUSES = [
  'in_stock',
  'issued',
  'scrapped',
  'sent_back',
] as const satisfies readonly SerialStatus[];
export const SERIAL_TONES: Record<SerialStatus, StatusTone> = {
  in_stock: 'success',
  issued: 'info',
  scrapped: 'neutral',
  sent_back: 'neutral',
};

/** Why somebody may ask for an adjustment, and whether it takes out or brings in; a count gives its
 * own reason. A correction may be either, so it is two choices. */
export const ASKED_REASONS = {
  damage: { reason: 'damage', way: 'out' },
  loss: { reason: 'loss', way: 'out' },
  found: { reason: 'found', way: 'in' },
  fewer: { reason: 'correction', way: 'out' },
  more: { reason: 'correction', way: 'in' },
} as const satisfies Record<string, { reason: AdjustmentReason; way: 'in' | 'out' }>;
export type AskedReason = keyof typeof ASKED_REASONS;
export const REASON_CHOICES = Object.keys(ASKED_REASONS) as AskedReason[];

/** The most that the API takes: lines of one operation, serial numbers of one line, and a note. */
export const MAX_LINES = 100;
export const MAX_SERIALS = 200;
export const MAX_NOTE = 500;

/** A quantity and a cost as the API stores them. */
export const QUANTITY = { whole: 9, decimals: 4 };
export const COST = { whole: 12, decimals: 4 };
