import { useTranslation } from 'react-i18next';

import { ListItem, ListScreen } from '@/components';

import { useRequestCatalogScreen } from '../hooks/useRequestCatalogScreen';

/** What the user may ask for (D-090): each type opens its form. */
export function RequestCatalogScreen() {
  const { t } = useTranslation();
  const screen = useRequestCatalogScreen();
  return (
    <ListScreen
      title={t('approvals.new')}
      allowed={screen.allowed}
      query={screen.query}
      search={screen.search}
      searchLabel={t('approvals.searchCatalog')}
      keyExtractor={(type) => type.id}
      renderItem={(type) => (
        <ListItem
          title={type.title}
          subtitle={type.description}
          icon={type.icon}
          onPress={() => screen.open(type.id)}
        />
      )}
      empty={{
        title: t('approvals.emptyCatalog'),
        message: t('approvals.emptyCatalogMessage'),
        icon: 'clipboard-text-outline',
      }}
      twoLine
    />
  );
}
