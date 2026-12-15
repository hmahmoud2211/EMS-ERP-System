import { useTranslation } from 'react-i18next';

import { AppText, ListScreen } from '@/components';

import { NotificationTypeSwitches } from '../components/NotificationTypeSwitches';
import { useNotificationTypesScreen } from '../hooks/useNotificationTypesScreen';

/** What the organization tells its people about, and how (D-091). */
export function NotificationTypesScreen() {
  const { t } = useTranslation();
  const screen = useNotificationTypesScreen();
  return (
    <ListScreen
      title={t('notifications.types.title')}
      allowed={screen.allowed}
      query={screen.query}
      search={screen.search}
      searchLabel={t('notifications.types.search')}
      header={<AppText tone="secondary">{t('notifications.types.intro')}</AppText>}
      keyExtractor={(type) => type.type_code}
      renderItem={(type) => <NotificationTypeSwitches {...screen.row(type)} />}
      empty={{ title: t('notifications.types.empty'), icon: 'bell-outline' }}
    />
  );
}
