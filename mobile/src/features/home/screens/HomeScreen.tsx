import { useTranslation } from 'react-i18next';

import { AppCard, AppText, LoadingState, ScreenContainer } from '@/components';

import { useHomeScreen } from '../hooks/useHomeScreen';

export function HomeScreen() {
  const { t } = useTranslation();
  const home = useHomeScreen();
  if (!home) return <LoadingState />;
  return (
    <ScreenContainer scroll inTabs>
      <AppText variant="headline" accessibilityRole="header">
        {home.greeting}
      </AppText>
      <AppText tone="secondary">{home.organizationName ?? t('home.noOrganization')}</AppText>
      {home.notices.map((notice) => (
        <AppCard key={notice} title={t('home.notices.title')}>
          <AppText>{notice}</AppText>
        </AppCard>
      ))}
    </ScreenContainer>
  );
}
