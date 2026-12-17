import { useTranslation } from 'react-i18next';

import { FilterBar, ListScreen } from '@/components';

import { LeadRow } from '../components/LeadRow';
import { useLeadsScreen } from '../hooks/useLeadsScreen';

/** Who asked for something, or may need it, and how far it went. */
export function LeadsScreen() {
  const { t } = useTranslation();
  const screen = useLeadsScreen();
  return (
    <ListScreen
      title={t('crm.leads.title')}
      allowed={screen.allowed}
      query={screen.query}
      search={screen.search}
      searchLabel={t('crm.leads.search')}
      sort={screen.sort}
      filtered={screen.filtered}
      onClearFilters={screen.clear}
      header={<FilterBar {...screen.filter} />}
      keyExtractor={(lead) => lead.id}
      renderItem={(lead) => <LeadRow item={screen.row(lead)} />}
      empty={{ title: t('crm.leads.empty'), icon: 'star-outline' }}
      create={screen.create}
      twoLine
    />
  );
}
