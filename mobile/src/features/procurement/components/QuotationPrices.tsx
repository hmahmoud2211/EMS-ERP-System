import { useTranslation } from 'react-i18next';

import { AppCard, AppText, FormErrorMessage, FormSection, FormTextField } from '@/components';

import type { QuotationFieldsProps } from '../hooks/useSupplierQuotationFormScreen';

/** A price for each thing that was asked for, left empty for what wasn't quoted. */
export function QuotationPrices({
  control,
  lines,
  problem,
}: Pick<QuotationFieldsProps, 'control' | 'lines' | 'problem'>) {
  const { t } = useTranslation();
  return (
    <FormSection title={t('procurement.quotations.prices')}>
      <AppText variant="caption" tone="secondary">
        {t('procurement.quotations.pricesHelper')}
      </AppText>
      {problem && <FormErrorMessage message={problem} />}
      {lines.map(({ id, what, quantity }) => (
        <AppCard key={id} title={what}>
          <AppText tone="secondary">{quantity}</AppText>
          <FormTextField
            control={control}
            name={`prices.${id}`}
            label={t('procurement.prices.unitPrice')}
            accessibilityLabel={t('procurement.quotations.priceOf', { what })}
            keyboardType="decimal-pad"
            ltr
          />
          <FormTextField
            control={control}
            name={`line_notes.${id}`}
            label={t('procurement.quotations.noteLabel')}
            accessibilityLabel={t('procurement.quotations.noteOf', { what })}
          />
        </AppCard>
      ))}
    </FormSection>
  );
}
