import { useTranslation } from 'react-i18next';

import { ListScreen, RecordRow } from '@/components';

import { useServiceCatalogueScreen } from '../hooks/useServiceCatalogueScreen';

/** The services that employees can ask for. There are few, so nothing to search with. */
export function ServiceCatalogueScreen() {
  const { t } = useTranslation();
  const { allowed, query, row, create } = useServiceCatalogueScreen();
  return (
    <ListScreen
      allowed={allowed}
      query={query}
      create={create}
      title={t('employeeServices.catalogue.title')}
      keyExtractor={(service) => service.id}
      renderItem={(service) => <RecordRow {...row(service)} />}
      empty={{
        title: t('employeeServices.catalogue.empty'),
        message: t('employeeServices.catalogue.emptyMessage'),
        icon: 'account-heart-outline',
      }}
      twoLine
    />
  );
}
