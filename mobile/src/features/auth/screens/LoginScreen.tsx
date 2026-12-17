import { useTranslation } from 'react-i18next';

import { AppButton, FormErrorMessage, FormTextField } from '@/components';

import { AuthFrame } from '../components/AuthFrame';
import { useLoginScreen } from '../hooks/useLoginScreen';

export function LoginScreen() {
  const { t } = useTranslation();
  const login = useLoginScreen();
  return (
    <AuthFrame
      icon="office-building-outline"
      title={t('auth.login.title')}
      message={login.notice}
      footer={
        <>
          <AppButton
            label={t('auth.login.forgot')}
            onPress={login.forgotPassword}
            variant="tertiary"
          />
          <AppButton
            label={login.otherLanguageName}
            icon="translate"
            onPress={login.switchLanguage}
            variant="tertiary"
            accessibilityHint={t('auth.login.languageHint')}
          />
        </>
      }
    >
      <FormTextField
        control={login.control}
        name="identifier"
        label={t('auth.login.identifier')}
        required
        ltr
        autoCapitalize="none"
        autoCorrect={false}
        autoComplete="username"
        textContentType="username"
        returnKeyType="next"
      />
      <FormTextField
        control={login.control}
        name="password"
        label={t('auth.login.password')}
        required
        secureTextEntry
        autoComplete="current-password"
        textContentType="password"
        returnKeyType="go"
        onSubmitEditing={login.submit}
      />
      {login.formError && <FormErrorMessage message={login.formError} />}
      <AppButton label={t('auth.login.submit')} onPress={login.submit} loading={login.submitting} />
    </AuthFrame>
  );
}
