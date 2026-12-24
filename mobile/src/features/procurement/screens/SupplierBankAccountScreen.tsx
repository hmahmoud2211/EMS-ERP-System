import { useTranslation } from 'react-i18next';

import {
  AccessDeniedScreen,
  ActionList,
  NoticeCard,
  QueryState,
  ReasonSheet,
  RevealSheet,
  ScreenContainer,
} from '@/components';

import { BankAccountCard } from '../components/BankAccountCard';
import { useSupplierBankAccountScreen } from '../hooks/useSupplierBankAccountScreen';

/** A supplier's bank account, for whoever asked for it and for whoever decides on it. */
export function SupplierBankAccountScreen() {
  const { t } = useTranslation();
  const { allowed, query, account, decision, items, reveal } = useSupplierBankAccountScreen();
  const title = t('procurement.bank.one');
  if (!allowed) return <AccessDeniedScreen title={title} />;
  if (!account) {
    return (
      <ScreenContainer title={title}>
        <QueryState query={query} />
      </ScreenContainer>
    );
  }
  return (
    <ScreenContainer scroll title={title}>
      <BankAccountCard account={account} />
      {decision.notice && (
        <NoticeCard
          title={t(`procurement.bank.${decision.notice}Title`)}
          message={t(`procurement.bank.${decision.notice}Message`)}
        />
      )}
      {account.replaces_id && account.status === 'pending' && (
        <NoticeCard
          title={t('procurement.bank.replacingTitle')}
          message={t('procurement.bank.replacing')}
        />
      )}
      <ActionList title={t('actions.title')} items={[...decision.items, ...items]} />
      <ReasonSheet {...decision.approve} />
      <ReasonSheet {...decision.reject} />
      <RevealSheet {...reveal} />
    </ScreenContainer>
  );
}
