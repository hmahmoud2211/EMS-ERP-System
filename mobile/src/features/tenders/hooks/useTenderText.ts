import { useMemo } from 'react';
import { useTranslation } from 'react-i18next';

import { useFormatters, useLocalizedName } from '@/localization';

import type { DeadlineRead, TenderListItem } from '../api/tendersApi';
import { DEADLINE_LOOKS, KIND_LABELS } from '../constants/tenderLooks';

/** How the module's records read: names in the user's language, and times on their clock. */
export function useTenderText() {
  const { t } = useTranslation();
  const format = useFormatters();
  const name = useLocalizedName();
  return useMemo(
    () => ({
      customer: ({ customer }: Pick<TenderListItem, 'customer'>) =>
        name(customer.name_en, customer.name_ar) || customer.number,
      kind: (kind: TenderListItem['kind']) => t(KIND_LABELS[kind]),
      /** "Site visit", or what an `other` one is called. */
      deadline: ({ kind, title }: Pick<DeadlineRead, 'kind' | 'title'>) =>
        title ?? t(DEADLINE_LOOKS[kind].label),
      money: (value: { amount: string; currency: string } | null | undefined) =>
        value ? format.money(value.amount, value.currency) : null,
      time: (value: string | null | undefined) => (value ? format.dateTime(value) : null),
      day: (value: string | null | undefined) => (value ? format.calendarDate(value) : null),
    }),
    [t, format, name],
  );
}
export type TenderText = ReturnType<typeof useTenderText>;
