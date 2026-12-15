import { useTranslation } from 'react-i18next';

import { ListScreen } from '@/components';

import { StructureRow } from '../components/StructureRow';
import { useOrganizationsScreen } from '../hooks/useOrganizationsScreen';

/** The group's organizations. */
export function OrganizationsScreen() {
  const { t } = useTranslation();
  const screen = useOrganizationsScreen();
  return (
    <ListScreen
      title={t('organizations.organizations.title')}
      allowed={screen.allowed}
      query={screen.query}
      search={screen.search}
      searchLabel={t('organizations.organizations.search')}
      keyExtractor={(item) => item.id}
      renderItem={(item) => <StructureRow {...screen.row(item)} />}
      empty={{ title: t('organizations.organizations.empty'), icon: 'domain' }}
      create={screen.create}
      twoLine
    />
  );
}
