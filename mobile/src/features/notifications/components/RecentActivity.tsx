import { router } from 'expo-router';
import { useTranslation } from 'react-i18next';
import { View } from 'react-native';

import { ActivityItem, AppCard, AppText, SectionHeader, WidgetBody } from '@/components';
import { ROUTES } from '@/config/routes';
import { useMomentText } from '@/hooks/useMomentText';
import { createStyles } from '@/theme';

import { notifications } from '../hooks/useNotificationQueries';
import { useOpenNotification } from '../hooks/useOpenNotification';
import { notificationLook } from '../utils/notificationLook';

const SHOWN = 5;

/** On Home: the latest that happened around the user, each a press away from its record. */
export function RecentActivity() {
  const { t } = useTranslation();
  const styles = useStyles();
  const when = useMomentText();
  const { open } = useOpenNotification();
  const query = notifications.useList('', true, { limit: SHOWN });
  return (
    <View style={styles.section}>
      <SectionHeader
        title={t('home.activity.title')}
        action={{
          label: t('home.activity.all'),
          accessibilityLabel: t('home.activity.allLabel'),
          onPress: () => router.navigate(ROUTES.notifications),
        }}
      />
      <AppCard>
        <WidgetBody query={query}>
          {query.items.length === 0 && (
            <AppText tone="secondary">{t('notifications.emptyAll')}</AppText>
          )}
          <View>
            {query.items.map((item, index) => (
              <ActivityItem
                key={item.id}
                title={item.title}
                detail={item.body}
                when={when(item.created_at)}
                {...notificationLook(item)}
                fresh={item.read_at === null ? t('notifications.new') : undefined}
                last={index === query.items.length - 1}
                onPress={() => open(item)}
              />
            ))}
          </View>
        </WidgetBody>
      </AppCard>
    </View>
  );
}

const useStyles = createStyles(({ spacing }) => ({ section: { gap: spacing.sm } }));
