import { useTranslation } from 'react-i18next';

import { FilterBar, ListScreen } from '@/components';

import { QuotationRow } from '../components/QuotationRow';
import { useQuotationsScreen } from '../hooks/useQuotationsScreen';

/** The quotations, found by number or title, the newest first. */
export function QuotationsScreen() {
  const { t } = useTranslation();
  const screen = useQuotationsScreen();
  return (
    <ListScreen
      title={t('sales.title')}
      allowed={screen.allowed}
      query={screen.query}
      search={screen.search}
      searchLabel={t('sales.list.search')}
      sort={screen.sort}
      filtered={screen.filtered}
      onClearFilters={screen.clear}
      header={<FilterBar {...screen.filter} />}
      keyExtractor={(quotation) => quotation.id}
      renderItem={(quotation) => <QuotationRow {...screen.row(quotation)} />}
      empty={{ title: t('sales.list.empty'), icon: 'file-document-multiple-outline' }}
      create={screen.create}
      twoLine
    />
  );
}
