import { useTranslation } from 'react-i18next';

import { AppText, DashboardGrid, LoadingState, NoticeCard, ScreenContainer } from '@/components';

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
      {home.mfaRequired && (
        <NoticeCard
          tone="warning"
          title={t('security.mfa.requiredTitle')}
          message={t('home.notices.mfaEnrollment')}
          action={{ label: t('home.notices.mfaAction'), onPress: home.setUpMfa }}
        />
      )}
      <DashboardGrid>
        {home.widgets.map(({ id, Component }) => (
          <Component key={id} />
        ))}
      </DashboardGrid>
    </ScreenContainer>
  );
}
