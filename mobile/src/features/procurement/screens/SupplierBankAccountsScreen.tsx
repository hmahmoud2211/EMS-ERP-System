import { useTranslation } from 'react-i18next';

import { FilterBar, LifecycleBadge, ListItem, ListScreen } from '@/components';

import { SupplierFilter } from '../components/SupplierFilter';
import { useSupplierBankAccountsScreen } from '../hooks/useSupplierBankAccountsScreen';

/** The suppliers' bank accounts, and those that wait for somebody's approval. */
export function SupplierBankAccountsScreen() {
  const { t } = useTranslation();
  const screen = useSupplierBankAccountsScreen();
  return (
    <ListScreen
      title={t('procurement.bank.title')}
      allowed={screen.allowed}
      query={screen.query}
      filtered={screen.filtered}
      onClearFilters={screen.clear}
      header={
        <>
          <FilterBar {...screen.statuses} />
          <SupplierFilter picker={screen.supplier} />
        </>
      }
      keyExtractor={(account) => account.id}
      renderItem={(account) => {
        const { status, ...row } = screen.row(account);
        return <ListItem {...row} trailing={<LifecycleBadge status={status} />} />;
      }}
      empty={{ title: t('procurement.bank.empty'), icon: 'bank-outline' }}
      create={screen.create}
      twoLine
    />
  );
}
