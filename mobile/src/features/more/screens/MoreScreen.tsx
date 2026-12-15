import { useTranslation } from 'react-i18next';

import { AppButton, AppCard, AppText, LoadingState, LtrText, ScreenContainer } from '@/components';

import { useMoreScreen } from '../hooks/useMoreScreen';

export function MoreScreen() {
  const { t } = useTranslation();
  const { summary, confirmSignOut } = useMoreScreen();
  if (!summary) return <LoadingState />;
  return (
    <ScreenContainer scroll inTabs>
      <AppText variant="headline" accessibilityRole="header">
        {t('nav.tabs.more')}
      </AppText>
      <AppCard title={t('more.account')}>
        <AppText variant="bodyStrong">{summary.displayName}</AppText>
        <LtrText tone="secondary">{summary.email}</LtrText>
      </AppCard>
      <AppCard title={t('more.organization')}>
        <AppText>{summary.organizationName ?? t('home.noOrganization')}</AppText>
      </AppCard>
      <AppButton
        label={t('actions.signOut')}
        onPress={confirmSignOut}
        variant="destructive"
        icon="logout"
      />
    </ScreenContainer>
  );
}
