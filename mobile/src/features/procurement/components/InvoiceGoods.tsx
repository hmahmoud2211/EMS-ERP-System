import { useTranslation } from 'react-i18next';

import { AppCard, AppText, FormErrorMessage, FormSection, FormTextField } from '@/components';
import { joinDetails } from '@/localization';

import type { InvoiceFormState } from '../hooks/useInvoiceForm';

/** How much of each thing on the order is billed, and at which price. */
export function InvoiceGoods({
  control,
  goods,
  goodsProblem,
}: Pick<InvoiceFormState, 'control' | 'goods' | 'goodsProblem'>) {
  const { t } = useTranslation();
  if (goods.length === 0) return null;
  return (
    <FormSection title={t('procurement.invoices.goods')}>
      <AppText variant="caption" tone="secondary">
        {t('procurement.invoices.goodsHelper')}
      </AppText>
      {goodsProblem && <FormErrorMessage message={goodsProblem} />}
      {goods.map(({ id, what, unit, ordered, came }, index) => (
        <AppCard key={id} title={what}>
          <AppText tone="secondary">
            {joinDetails([
              t('procurement.orders.ordered', { quantity: ordered }),
              t('procurement.orders.came', { quantity: came }),
            ])}
          </AppText>
          <FormTextField
            control={control}
            name={`goods.${index}.quantity`}
            label={t('procurement.requests.line.quantityIn', { unit })}
            accessibilityLabel={t('procurement.invoices.quantityOf', { what })}
            keyboardType="decimal-pad"
            ltr
          />
          <FormTextField
            control={control}
            name={`goods.${index}.unit_price`}
            label={t('procurement.prices.unitPrice')}
            accessibilityLabel={t('procurement.quotations.priceOf', { what })}
            keyboardType="decimal-pad"
            ltr
          />
        </AppCard>
      ))}
    </FormSection>
  );
}
