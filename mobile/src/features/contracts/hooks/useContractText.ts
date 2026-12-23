import { useMemo } from 'react';
import { useTranslation } from 'react-i18next';

import type { Schema } from '@/api';
import { useFormatters, useLocalizedName } from '@/localization';
import { plainDecimal } from '@/utils/decimals';

import type { GuaranteeKind } from '../api/contractsApi';
import { GUARANTEE_KIND_LABELS } from '../constants/contractLooks';

/** How a contract reads: its customer in the user's language, amounts in its currency, days,
 * and percentages. */
export function useContractText() {
  const { t } = useTranslation();
  const format = useFormatters();
  const name = useLocalizedName();
  return useMemo(
    () => ({
      customer: ({ customer }: { customer: Schema<'CustomerSummary'> }) =>
        name(customer.name_en, customer.name_ar) || customer.number,
      money: format.money,
      /** A plain amount in the contract's currency; a change shows its sign. */
      amount: (value: string, currency: string, signed = false) => {
        const text = format.money(value, currency);
        return signed && !value.startsWith('-') ? `+${text}` : text;
      },
      day: (value: string | null | undefined) => (value ? format.calendarDate(value) : null),
      /** "1 Jan 2027 to 31 Dec 2027", or as much of it as is known. */
      span: (from: string | null, to: string | null) =>
        from && to
          ? t('contracts.list.runs', {
              from: format.calendarDate(from),
              to: format.calendarDate(to),
            })
          : null,
      percent: (value: string) =>
        t('contracts.percent', { value: format.decimal(plainDecimal(value)) }),
      count: (value: number) => format.number(value),
      months: format.months,
      days: (count: number) => format.days(String(count)),
      kind: (kind: GuaranteeKind) => t(GUARANTEE_KIND_LABELS[kind]),
    }),
    [t, format, name],
  );
}
export type ContractText = ReturnType<typeof useContractText>;
