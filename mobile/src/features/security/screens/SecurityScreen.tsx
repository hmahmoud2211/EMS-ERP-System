import { useTranslation } from 'react-i18next';

import { AppSwitch, ListGroup, ListItem, LoadingState, ScreenContainer } from '@/components';

import { useSecurityScreen } from '../hooks/useSecurityScreen';

export function SecurityScreen() {
  const { t } = useTranslation();
  const security = useSecurityScreen();
  if (!security) return <LoadingState />;
  return (
    <ScreenContainer scroll title={t('security.title')}>
      <ListGroup>
        <ListItem
          title={t('security.password')}
          subtitle={security.passwordChanged}
          icon="key-outline"
          onPress={security.openPassword}
        />
        <ListItem
          title={t('security.mfa.title')}
          subtitle={security.mfa}
          icon="two-factor-authentication"
          onPress={security.openTwoStep}
        />
        <ListItem
          title={t('security.sessions.title')}
          icon="cellphone"
          onPress={security.openSessions}
        />
      </ListGroup>
      {security.biometric && (
        <AppSwitch
          label={t('security.biometric.title')}
          description={t('security.biometric.description')}
          value={security.biometric.value}
          disabled={security.biometric.saving}
          onValueChange={security.biometric.onValueChange}
        />
      )}
    </ScreenContainer>
  );
}
