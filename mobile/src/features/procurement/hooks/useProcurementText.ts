import { useMemo } from 'react';
import { useTranslation } from 'react-i18next';

import type { Schema } from '@/api';
import { useStockText } from '@/features/inventory';
import { useFormatters, useLanguage } from '@/localization';

import type { NamedProduct, PurchaseRequestListItem, UnitSummary } from '../api/purchasingApi';

interface Wanted {
  product: NamedProduct | null;
  description: string | null;
}

type UnitName = Pick<UnitSummary, 'code' | 'name_ar'>;
type Origin = Pick<PurchaseRequestListItem, 'department' | 'warehouse'>;

/** How the module's records read in the interface language. */
export function useProcurementText() {
  const { t } = useTranslation();
  const format = useFormatters();
  const language = useLanguage();
  const { named, quantity } = useStockText();
  return useMemo(
    () => ({
      /** A supplier, a category, or a department. */
      named,
      quantity,
      /** What something is counted in, as its quantities say it. */
      unit: (unit: UnitName) => (language === 'ar' ? (unit.name_ar ?? unit.code) : unit.code),
      /** What a line is about: a product by its name, or what somebody described. */
      what: ({ product, description }: Wanted) => (product ? named(product) : (description ?? '')),
      /** What a request is for: a department, a warehouse, or another module's record. */
      origin: ({ department, warehouse }: Origin) => {
        const place = department ?? warehouse;
        return place ? named(place) : t('procurement.requests.origins.source');
      },
      money: (value: Schema<'Money'>) => format.money(value.amount, value.currency),
      amount: format.money,
      day: (value: string | null | undefined) => (value ? format.calendarDate(value) : null),
      /** When somebody did something. */
      moment: (value: string | null | undefined) => (value ? format.dateTime(value) : null),
      days: (count: number | null) => (count === null ? null : format.days(String(count))),
      score: (value: string | number) =>
        t('procurement.evaluations.score', { score: format.decimal(String(value)) }),
      number: (value: number) => format.number(value),
    }),
    [t, format, language, named, quantity],
  );
}
export type ProcurementText = ReturnType<typeof useProcurementText>;
