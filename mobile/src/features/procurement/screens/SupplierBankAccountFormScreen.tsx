import { useTranslation } from 'react-i18next';

import { AppCard, BankDetailsFields, DetailRow, FormScreen, NoticeCard } from '@/components';

import { useSupplierBankAccountFormScreen } from '../hooks/useSupplierBankAccountFormScreen';

/** A bank account to pay a supplier to, for somebody else to approve. */
export function SupplierBankAccountFormScreen() {
  const { t } = useTranslation();
  const { screen, control, supplier, replacing } = useSupplierBankAccountFormScreen();
  return (
    <FormScreen {...screen}>
      <AppCard>
        <DetailRow label={t('procurement.suppliers.one')} value={supplier} />
      </AppCard>
      <NoticeCard
        title={t(`procurement.bank.${replacing ? 'replacing' : 'waits'}Title`)}
        message={t(replacing ? 'procurement.bank.replacing' : 'procurement.bank.waitsMessage')}
      />
      <BankDetailsFields control={control} />
    </FormScreen>
  );
}
