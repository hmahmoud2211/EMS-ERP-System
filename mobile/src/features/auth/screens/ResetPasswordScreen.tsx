import { useTranslation } from 'react-i18next';

import { AppButton, FormErrorMessage } from '@/components';

import { AuthFrame } from '../components/AuthFrame';
import { NewPasswordFields } from '../components/NewPasswordFields';
import { useResetPasswordScreen } from '../hooks/useResetPasswordScreen';

export function ResetPasswordScreen() {
  const { t } = useTranslation();
  const screen = useResetPasswordScreen();
  if (screen.done) {
    return (
      <AuthFrame
        icon="check-circle-outline"
        title={t('auth.reset.doneTitle')}
        message={t('auth.reset.doneMessage')}
        footer={<AppButton label={t('auth.login.submit')} onPress={screen.signIn} />}
      />
    );
  }
  if (screen.invalid) {
    return (
      <AuthFrame
        icon="link-variant"
        title={t('auth.link.invalidTitle')}
        message={t('auth.link.invalidMessage')}
        footer={
          <>
            <AppButton label={t('auth.reset.requestNew')} onPress={screen.requestNewLink} />
            <AppButton label={t('auth.backToSignIn')} onPress={screen.signIn} variant="tertiary" />
          </>
        }
      />
    );
  }
  return (
    <AuthFrame
      icon="key-outline"
      title={t('auth.reset.title')}
      message={t('auth.reset.instructions')}
    >
      <NewPasswordFields control={screen.control} onSubmit={screen.submit} />
      {screen.formError && <FormErrorMessage message={screen.formError} />}
      <AppButton
        label={t('auth.reset.submit')}
        onPress={screen.submit}
        loading={screen.submitting}
      />
    </AuthFrame>
  );
}
