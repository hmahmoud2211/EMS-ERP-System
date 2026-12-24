import { useTranslation } from 'react-i18next';

import { AppCard, AppText, DetailRow, LifecycleBadge } from '@/components';
import { isolateLtr } from '@/localization';

import type { SupplierBankAccountRead } from '../api/suppliersApi';
import { useProcurementText } from '../hooks/useProcurementText';

/** A supplier's bank account, with only the end of its number, who asked for it, and who decided. */
export function BankAccountCard({ account }: { account: SupplierBankAccountRead }) {
  const { t } = useTranslation();
  const text = useProcurementText();
  const { number_ending: ending, decision_note: note } = account;
  return (
    <AppCard>
      <AppText variant="title" accessibilityRole="header">
        {text.named(account.supplier)}
      </AppText>
      <LifecycleBadge status={account.status} />
      <DetailRow label={t('bank.bank')} value={account.bank_name} />
      <DetailRow label={t('bank.holder')} value={account.holder_name} />
      <DetailRow
        label={t(`bank.numberTypes.${account.number_type}`)}
        value={ending ? t('bank.ending', { ending: isolateLtr(ending) }) : t('bank.hidden')}
      />
      <DetailRow label={t('bank.swift')} value={account.swift_code} ltr />
      <DetailRow label={t('bank.currency')} value={account.currency_code} ltr />
      <DetailRow label={t('procurement.bank.askedBy')} value={account.requested_by?.display_name} />
      <DetailRow label={t('procurement.bank.askedAt')} value={text.moment(account.created_at)} />
      {account.decided_at && (
        <>
          <DetailRow
            label={t('procurement.bank.decidedBy')}
            value={account.decided_by?.display_name}
          />
          <DetailRow
            label={t('procurement.bank.decidedAt')}
            value={text.moment(account.decided_at)}
          />
        </>
      )}
      {note && <DetailRow label={t('procurement.bank.note')} value={note} />}
    </AppCard>
  );
}
