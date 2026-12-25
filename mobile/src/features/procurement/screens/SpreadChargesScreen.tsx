import { useTranslation } from 'react-i18next';

import { AppCard, DetailRow, FormRadioGroup, FormRecordsPicker, FormScreen } from '@/components';

import { useSpreadChargesScreen } from '../hooks/useSpreadChargesScreen';

/** What an invoice charges beside goods, and the deliveries it was paid for. */
export function SpreadChargesScreen() {
  const { t } = useTranslation();
  const { screen, control, charges, amount, receipts, bases } = useSpreadChargesScreen();
  return (
    <FormScreen {...screen}>
      <AppCard title={t('procurement.invoices.chargesTitle')}>
        {charges.map((charge) => (
          <DetailRow
            key={charge.id}
            label={t(`procurement.invoices.charges.${charge.kind}`)}
            value={amount(charge.amount)}
          />
        ))}
      </AppCard>
      <FormRecordsPicker
        control={control}
        name="receipts"
        label={t('procurement.invoices.landed.over')}
        helper={t('procurement.invoices.landed.overHelper')}
        source={receipts}
        required
      />
      <FormRadioGroup
        control={control}
        name="basis"
        label={t('procurement.invoices.landed.basis')}
        options={bases}
      />
    </FormScreen>
  );
}
