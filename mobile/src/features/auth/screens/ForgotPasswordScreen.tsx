import { useTranslation } from 'react-i18next';

import { AppButton, FormErrorMessage, FormTextField } from '@/components';

import { AuthFrame } from '../components/AuthFrame';
import { useForgotPasswordScreen } from '../hooks/useForgotPasswordScreen';

export function ForgotPasswordScreen() {
  const { t } = useTranslation();
  const screen = useForgotPasswordScreen();
  const back = (
    <AppButton
      label={t('auth.backToSignIn')}
      onPress={screen.backToSignIn}
      variant={screen.sent ? 'primary' : 'tertiary'}
    />
  );
  if (screen.sent) {
    return (
      <AuthFrame
        icon="email-outline"
        title={t('auth.forgot.sentTitle')}
        message={t('auth.forgot.sentMessage')}
        footer={back}
      />
    );
  }
  return (
    <AuthFrame
      icon="key-outline"
      title={t('auth.forgot.title')}
      message={t('auth.forgot.instructions')}
      footer={back}
    >
      <FormTextField
        control={screen.control}
        name="identifier"
        label={t('auth.login.identifier')}
        required
        ltr
        autoCapitalize="none"
        autoCorrect={false}
        autoComplete="username"
        textContentType="username"
        returnKeyType="send"
        onSubmitEditing={screen.submit}
      />
      {screen.formError && <FormErrorMessage message={screen.formError} />}
      <AppButton
        label={t('auth.forgot.submit')}
        onPress={screen.submit}
        loading={screen.submitting}
      />
    </AuthFrame>
  );
}
