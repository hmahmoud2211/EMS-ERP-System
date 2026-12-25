import { useTranslation } from 'react-i18next';

import { FilterBar, LifecycleBadge, ListItem, ListScreen } from '@/components';

import { SupplierFilter } from '../components/SupplierFilter';
import { useSupplierInvoicesScreen } from '../hooks/useSupplierInvoicesScreen';

/** What suppliers billed, and which of it doesn't match what was ordered and came. */
export function SupplierInvoicesScreen() {
  const { t } = useTranslation();
  const screen = useSupplierInvoicesScreen();
  return (
    <ListScreen
      title={t('procurement.invoices.title')}
      allowed={screen.allowed}
      query={screen.query}
      search={screen.search}
      searchLabel={t('procurement.invoices.search')}
      sort={screen.sort}
      filtered={screen.filtered}
      onClearFilters={screen.clear}
      header={
        <>
          <FilterBar {...screen.filter} />
          {screen.supplier && <SupplierFilter picker={screen.supplier} />}
        </>
      }
      keyExtractor={(invoice) => invoice.id}
      renderItem={(invoice) => {
        const { status, ...row } = screen.row(invoice);
        return <ListItem {...row} trailing={<LifecycleBadge status={status} />} />;
      }}
      empty={{ title: t('procurement.invoices.none'), icon: 'file-document-outline' }}
      create={screen.create}
      twoLine
    />
  );
}
