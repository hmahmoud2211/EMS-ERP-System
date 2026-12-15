import { useTranslation } from 'react-i18next';

import { AccessDeniedScreen, AppText, EmptyState, QueryState, ScreenContainer } from '@/components';

import { FeatureFlagGroup } from '../components/FeatureFlagGroup';
import { useFeatureFlagsScreen } from '../hooks/useFeatureFlagsScreen';

/** The features the organization has, each with its own choice (D-074). */
export function FeatureFlagsScreen() {
  const { t } = useTranslation();
  const screen = useFeatureFlagsScreen();
  if (!screen.allowed) return <AccessDeniedScreen title={screen.title} />;
  if (!screen.query.data) {
    return (
      <ScreenContainer title={screen.title}>
        <QueryState query={screen.query} />
      </ScreenContainer>
    );
  }
  return (
    <ScreenContainer scroll title={screen.title}>
      <AppText tone="secondary">{t('settings.flags.intro')}</AppText>
      {screen.flags.length === 0 ? (
        <EmptyState title={t('settings.flags.empty')} />
      ) : (
        screen.flags.map((flag) => <FeatureFlagGroup key={flag.key} flag={flag} />)
      )}
    </ScreenContainer>
  );
}
