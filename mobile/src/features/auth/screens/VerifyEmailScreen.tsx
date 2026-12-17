import { useTranslation } from 'react-i18next';

import {
  AppButton,
  AppText,
  ErrorState,
  FormErrorMessage,
  LoadingState,
  ScreenContainer,
} from '@/components';

import { AuthFrame } from '../components/AuthFrame';
import { useVerifyEmailScreen } from '../hooks/useVerifyEmailScreen';

export function VerifyEmailScreen() {
  const { t } = useTranslation();
  const screen = useVerifyEmailScreen();
  const next = screen.signedIn ? t('auth.verify.continue') : t('auth.login.submit');
  if (screen.status === 'verifying') return <LoadingState />;
  if (screen.status === 'failed') {
    return (
      <ScreenContainer centered>
        <ErrorState error={screen.error} onRetry={screen.retry} />
      </ScreenContainer>
    );
  }
  if (screen.status === 'verified') {
    return (
      <AuthFrame
        icon="check-circle-outline"
        title={t('auth.verify.doneTitle')}
        message={t('auth.verify.doneMessage')}
        footer={<AppButton label={next} onPress={screen.next} />}
      />
    );
  }
  return (
    <AuthFrame
      icon="link-variant"
      title={t('auth.link.invalidTitle')}
      message={t('auth.link.invalidMessage')}
      footer={
        <>
          {screen.signedIn ? (
            <AppButton
              label={t('auth.verify.resend')}
              onPress={screen.resend}
              loading={screen.resending}
            />
          ) : (
            <AppText tone="secondary" align="center">
              {t('auth.verify.signInToResend')}
            </AppText>
          )}
          {screen.resendError && <FormErrorMessage message={screen.resendError} />}
          <AppButton
            label={next}
            onPress={screen.next}
            variant={screen.signedIn ? 'tertiary' : 'primary'}
          />
        </>
      }
    />
  );
}
