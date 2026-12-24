import { useTranslation } from 'react-i18next';

import { RecordPicker } from '@/components';

import type { useSupplierFilter } from '../hooks/useSupplierFilter';

/** The picker above a list that narrows it to one supplier. */
export function SupplierFilter({
  picker,
}: {
  picker: ReturnType<typeof useSupplierFilter>['picker'];
}) {
  const { t } = useTranslation();
  return (
    <RecordPicker
      {...picker}
      label={t('procurement.suppliers.one')}
      placeholder={t('procurement.prices.allSuppliers')}
      clearable
    />
  );
}
