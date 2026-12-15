import { useTranslation } from 'react-i18next';

import { ListScreen, RecordTreeRow } from '@/components';

import { useCostCentersScreen } from '../hooks/useCostCentersScreen';

/** The cost centers as an outline: each under its parent, collapsible. */
export function CostCentersScreen() {
  const { t } = useTranslation();
  const screen = useCostCentersScreen();
  return (
    <ListScreen
      title={t('organizations.costCenters.title')}
      allowed={screen.allowed}
      query={screen.query}
      search={screen.search}
      searchLabel={t('organizations.costCenters.search')}
      keyExtractor={(row) => row.item.id}
      renderItem={(row) => <RecordTreeRow {...screen.row(row)} />}
      empty={{ title: t('organizations.costCenters.empty'), icon: 'chart-tree' }}
      create={screen.create}
      twoLine
    />
  );
}
