import { useTranslation } from 'react-i18next';

import { AppCard, AppSwitch, AppText, EmptyState, QueryState, ScreenContainer } from '@/components';

import { useNotificationPreferencesScreen } from '../hooks/useNotificationPreferencesScreen';

/** What reaches the user outside the app, by kind (D-091). */
export function NotificationPreferencesScreen() {
  const { t } = useTranslation();
  const { query, kinds } = useNotificationPreferencesScreen();
  const title = t('notifications.preferences.title');
  if (!query.data) {
    return (
      <ScreenContainer title={title}>
        <QueryState query={query} />
      </ScreenContainer>
    );
  }
  return (
    <ScreenContainer scroll title={title}>
      <AppText tone="secondary">{t('notifications.preferences.intro')}</AppText>
      {kinds.length === 0 && <EmptyState title={t('notifications.preferences.empty')} />}
      {kinds.map((kind) => (
        <AppCard key={kind.key} title={kind.title}>
          {kind.channels.length === 0 && (
            <AppText tone="secondary">{t('notifications.preferences.appOnly')}</AppText>
          )}
          {kind.channels.map(({ channel, enabled, ...control }) => (
            <AppSwitch key={channel} value={enabled} {...control} variant="plain" />
          ))}
        </AppCard>
      ))}
    </ScreenContainer>
  );
}
