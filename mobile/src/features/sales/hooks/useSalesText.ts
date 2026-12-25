import { useMemo } from 'react';
import { useTranslation } from 'react-i18next';

import { type TranslationKey, useFormatters, useLocalizedName } from '@/localization';
import { plainDecimal } from '@/utils/decimals';

import type { CustomerSummary, LineKind, LineRead } from '../api/salesApi';

export const KIND_LABELS: Record<LineKind, TranslationKey> = {
  equipment: 'sales.kinds.equipment',
  labor: 'sales.kinds.labor',
  installation: 'sales.kinds.installation',
  engineering: 'sales.kinds.engineering',
  subcontractor: 'sales.kinds.subcontractor',
  shipping_customs: 'sales.kinds.shipping_customs',
  other: 'sales.kinds.other',
};

/** How the module's records read: names in the user's language, and amounts in a currency. */
export function useSalesText() {
  const { t } = useTranslation();
  const format = useFormatters();
  const name = useLocalizedName();
  return useMemo(
    () => ({
      customer: (customer: CustomerSummary) =>
        name(customer.name_en, customer.name_ar) || customer.number,
      product: (product: NonNullable<LineRead['product']>) =>
        name(product.name_en, product.name_ar) || product.number,
      kind: (kind: LineKind) => t(KIND_LABELS[kind]),
      /** "12 m × EGP 150.00". */
      measure: (line: LineRead, currency: string) =>
        t('sales.lines.measure', {
          quantity: format.decimal(plainDecimal(line.quantity)),
          unit: line.unit,
          price: format.money(line.unit_price, currency),
        }),
      money: format.money,
      count: (value: number) => format.number(value),
      /** "Revision 2". */
      revision: (no: number) => t('sales.revisions.number', { no: format.number(no) }),
      /** "2. Field instruments". */
      section: ({ position, title }: { position: number; title: string }) =>
        t('sales.sections.heading', { no: format.number(position), title }),
      percent: (value: string) =>
        t('sales.percent', { value: format.decimal(plainDecimal(value)) }),
      day: (value: string | null | undefined) => (value ? format.calendarDate(value) : null),
    }),
    [t, format, name],
  );
}
export type SalesText = ReturnType<typeof useSalesText>;
