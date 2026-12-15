import { Redirect } from 'expo-router';
import { useTranslation } from 'react-i18next';
import { ActivityIndicator } from 'react-native';

import { AppText, ScreenContainer, StateMessage, UpgradeRequiredState } from '@/components';
import { ROUTES } from '@/config/routes';
import { useTheme } from '@/theme';

import { useStartupScreen } from '../hooks/useStartupScreen';

export function StartupScreen() {
  const { t } = useTranslation();
  const { colors } = useTheme();
  const { appName, status, upgradeRequired, retry } = useStartupScreen();
  if (status === 'signedIn') return <Redirect href={ROUTES.home} />;
  if (status === 'signedOut') return <Redirect href={ROUTES.login} />;
  if (status === 'locked') return <Redirect href={ROUTES.unlock} />;
  return (
    <ScreenContainer centered>
      {upgradeRequired ? (
        <UpgradeRequiredState />
      ) : status === 'unreachable' ? (
        <StateMessage
          icon="cloud-off-outline"
          title={t('states.offlineTitle')}
          message={t('startup.unreachable')}
          action={{ label: t('actions.retry'), onPress: retry }}
        />
      ) : (
        <>
          <AppText variant="headline" align="center" accessibilityRole="header">
            {appName}
          </AppText>
          <ActivityIndicator color={colors.primary} accessibilityLabel={t('app.loading')} />
        </>
      )}
    </ScreenContainer>
  );
}
