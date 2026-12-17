import { useTranslation } from 'react-i18next';

import { AppCard, AppText, DetailRow } from '@/components';
import { useFormatters } from '@/localization';
import { isZeroDecimal } from '@/utils/decimals';

import type { BalanceFigures, LeaveBalance } from '../api/leaveApi';
import { useBalanceText } from '../hooks/useBalanceText';

// What the balance is made of, in the order it comes about. What was given and used always shows.
const PARTS = [
  { field: 'carried_over', always: false },
  { field: 'granted', always: true },
  { field: 'adjusted', always: false },
  { field: 'used', always: true },
  { field: 'expired', always: false },
  { field: 'pending', always: false },
] as const satisfies readonly { field: keyof BalanceFigures; always: boolean }[];

export interface FiguresCardProps {
  balance: LeaveBalance;
  /** Translated: the leave year they are of. */
  year: string;
}

/** What is left of a type of leave, and how that comes about. */
export function FiguresCard({ balance, year }: FiguresCardProps) {
  const { t } = useTranslation();
  const format = useFormatters();
  const text = useBalanceText();
  const { figures } = balance;
  if (!figures) return null;
  const expiring = text.expiring(balance);
  return (
    <AppCard title={year}>
      <AppText variant="title">{text.remaining(balance)}</AppText>
      {expiring && <AppText tone="secondary">{expiring}</AppText>}
      {PARTS.filter(({ field, always }) => always || !isZeroDecimal(figures[field])).map(
        ({ field }) => (
          <DetailRow
            key={field}
            label={t(`leave.figures.${field}`)}
            value={format.days(figures[field])}
          />
        ),
      )}
    </AppCard>
  );
}
