import { router } from 'expo-router';
import { useTranslation } from 'react-i18next';

import { AppText, DashboardRow, DashboardWidget } from '@/components';
import { ROUTES } from '@/config/routes';

import { announcements } from '../hooks/useAnnouncementQueries';
import { useAnnouncementText } from '../hooks/useAnnouncementText';

const SHOWN = 3;

/** On Home: the latest of what the organization tells its people. */
export function AnnouncementsWidget() {
  const { t } = useTranslation();
  const text = useAnnouncementText();
  const query = announcements.useList('', true, { limit: SHOWN });
  return (
    <DashboardWidget
      title={t('modules.communication.title')}
      icon="bullhorn-outline"
      onPress={() => router.push(ROUTES.announcements)}
      query={query}
    >
      {query.items.length === 0 && <AppText tone="secondary">{t('communication.empty')}</AppText>}
      {query.items.map((item) => (
        <DashboardRow
          key={item.id}
          title={text.title(item)}
          detail={text.when(item)}
          onPress={() =>
            router.push({ pathname: ROUTES.announcement, params: { announcementId: item.id } })
          }
        />
      ))}
    </DashboardWidget>
  );
}
