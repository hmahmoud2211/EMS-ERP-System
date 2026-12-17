import { useMemo } from 'react';
import { useTranslation } from 'react-i18next';

import { joinDetails, useFormatters, useLocalizedName } from '@/localization';
import { plainDecimal } from '@/utils/decimals';

import type { ActivityKind, Money } from '../api/crmApi';

interface Named {
  name_en: string | null;
  name_ar: string | null;
}

/** How the module's records read in the interface language. */
export function useCrmText() {
  const { t } = useTranslation();
  const name = useLocalizedName();
  const format = useFormatters();
  return useMemo(() => {
    const money = (value: Money) => format.money(value.amount, value.currency);
    return {
      /** A customer, a stage, or an entry of a list; null for none. */
      named: (record: Named | null | undefined) =>
        record ? name(record.name_en, record.name_ar) : null,
      money: (value: Money | null) => (value ? money(value) : null),
      /** One sum for each currency: amounts in different ones are never added up. */
      sums: (values: readonly Money[]) => joinDetails(values.map(money)),
      percent: (value: string) => t('crm.percent', { value: format.decimal(plainDecimal(value)) }),
      kind: (kind: ActivityKind) => t(`crm.activities.kinds.${kind}`),
    };
  }, [t, name, format]);
}
