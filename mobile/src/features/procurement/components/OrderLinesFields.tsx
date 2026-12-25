import { useTranslation } from 'react-i18next';

import {
  AppCard,
  AppText,
  FormDateField,
  FormErrorMessage,
  FormSection,
  FormTextField,
} from '@/components';

import type { OrderFieldsProps } from '../hooks/useOrderFormScreen';

/** How much of each thing that the request needs is ordered here, and at which price. */
export function OrderLinesFields({
  control,
  lines,
  problem,
}: Pick<OrderFieldsProps, 'control' | 'lines' | 'problem'>) {
  const { t } = useTranslation();
  if (lines.length === 0) return null;
  return (
    <FormSection title={t('procurement.orders.lines')}>
      <AppText variant="caption" tone="secondary">
        {t('procurement.orders.linesHelper')}
      </AppText>
      {problem && <FormErrorMessage message={problem} />}
      {lines.map(({ id, what, needed, unit }, index) => (
        <AppCard key={id} title={what}>
          <AppText tone="secondary">{t('procurement.orders.needed', { quantity: needed })}</AppText>
          <FormTextField
            control={control}
            name={`lines.${index}.quantity`}
            label={t('procurement.requests.line.quantityIn', { unit })}
            accessibilityLabel={t('procurement.orders.quantityOf', { what })}
            keyboardType="decimal-pad"
            ltr
          />
          <FormTextField
            control={control}
            name={`lines.${index}.unit_price`}
            label={t('procurement.prices.unitPrice')}
            accessibilityLabel={t('procurement.quotations.priceOf', { what })}
            keyboardType="decimal-pad"
            ltr
          />
          <FormDateField
            control={control}
            name={`lines.${index}.expected_on`}
            label={t('procurement.orders.lineDay')}
            clearable
          />
          <FormTextField
            control={control}
            name={`lines.${index}.note`}
            label={t('procurement.requests.line.note')}
            accessibilityLabel={t('procurement.quotations.noteOf', { what })}
          />
        </AppCard>
      ))}
    </FormSection>
  );
}
