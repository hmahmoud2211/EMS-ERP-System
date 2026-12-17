import { Redirect } from 'expo-router';
import { useTranslation } from 'react-i18next';

import { AppButton, FormErrorMessage } from '@/components';
import { ROUTES } from '@/config/routes';

import { AuthFrame } from '../components/AuthFrame';
import { useUnlockScreen } from '../hooks/useUnlockScreen';

export function UnlockScreen() {
  const { t } = useTranslation();
  const screen = useUnlockScreen();
  if (screen.status !== 'locked') {
    // Startup shows the renewal, Home, or the retry when the API is out of reach.
    return <Redirect href={screen.status === 'signedOut' ? ROUTES.login : ROUTES.startup} />;
  }
  return (
    <AuthFrame
      icon="lock-outline"
      title={t('auth.unlock.title')}
      message={t('auth.unlock.message')}
      footer={
        <AppButton
          label={t('auth.unlock.usePassword')}
          variant="tertiary"
          onPress={screen.usePassword}
          disabled={screen.unlocking}
        />
      }
    >
      {screen.failed && <FormErrorMessage message={t('auth.unlock.failed')} />}
      <AppButton
        label={t('auth.unlock.submit')}
        icon="fingerprint"
        onPress={screen.unlock}
        loading={screen.unlocking}
      />
    </AuthFrame>
  );
}
