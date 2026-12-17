import { useTranslation } from 'react-i18next';

import { AppTabs, DataList, ScreenContainer } from '@/components';
import { ActivityHeader } from '@/navigation/ActivityHeader';

import { NotificationListActions } from '../components/NotificationListActions';
import { NotificationRow } from '../components/NotificationRow';
import { useNotificationsScreen } from '../hooks/useNotificationsScreen';

/** The Notifications tab: what happened that concerns the user (D-091). */
export function NotificationsScreen() {
  const { t } = useTranslation();
  const screen = useNotificationsScreen();
  return (
    <ScreenContainer inTabs header={<ActivityHeader tab="notifications" />}>
      <AppTabs tabs={screen.tabs} value={screen.view} onChange={screen.setView} />
      <DataList
        query={screen.query}
        header={
          <NotificationListActions
            readAll={screen.readAll}
            openPreferences={screen.openPreferences}
          />
        }
        keyExtractor={(notification) => notification.id}
        renderItem={(notification) => (
          <NotificationRow
            notification={notification}
            onPress={() => screen.open(notification)}
            onRead={() => screen.markRead(notification)}
          />
        )}
        empty={{
          title: t(
            screen.view === 'unread' ? 'notifications.emptyUnread' : 'notifications.emptyAll',
          ),
          icon: 'bell-outline',
        }}
        twoLine
      />
    </ScreenContainer>
  );
}
