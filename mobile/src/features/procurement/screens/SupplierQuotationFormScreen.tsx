import { useTranslation } from 'react-i18next';

import { AppCard, DetailRow, FormScreen } from '@/components';

import { QuotationFields } from '../components/QuotationFields';
import { QuotationPrices } from '../components/QuotationPrices';
import { useSupplierQuotationFormScreen } from '../hooks/useSupplierQuotationFormScreen';

/** What a supplier quoted, written down or corrected. */
export function SupplierQuotationFormScreen() {
  const { t } = useTranslation();
  const { screen, supplier, fields } = useSupplierQuotationFormScreen();
  return (
    <FormScreen {...screen}>
      <AppCard>
        <DetailRow label={t('procurement.quotations.fields.supplier')} value={supplier} />
      </AppCard>
      <QuotationFields {...fields} />
      <QuotationPrices {...fields} />
    </FormScreen>
  );
}
