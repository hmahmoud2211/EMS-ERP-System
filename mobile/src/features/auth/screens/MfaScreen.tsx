import { Redirect } from 'expo-router';
import { useTranslation } from 'react-i18next';

import { AppButton, FormErrorMessage, FormTextField } from '@/components';
import { ROUTES } from '@/config/routes';

import { AuthFrame } from '../components/AuthFrame';
import { useMfaScreen } from '../hooks/useMfaScreen';

export function MfaScreen() {
  const { t } = useTranslation();
  const { missing, control, submit, submitting, formError, expired, backToSignIn } = useMfaScreen();
  if (missing) return <Redirect href={ROUTES.login} />;
  return (
    <AuthFrame
      icon="two-factor-authentication"
      title={t('auth.mfa.title')}
      message={t('auth.mfa.instructions')}
      footer={
        <AppButton
          label={t('auth.backToSignIn')}
          onPress={backToSignIn}
          variant={expired ? 'primary' : 'tertiary'}
        />
      }
    >
      <FormTextField
        control={control}
        name="code"
        label={t('auth.mfa.code')}
        required
        ltr
        editable={!expired}
        autoCapitalize="characters"
        autoCorrect={false}
        autoComplete="one-time-code"
        textContentType="oneTimeCode"
        returnKeyType="go"
        onSubmitEditing={submit}
      />
      {formError && <FormErrorMessage message={formError} />}
      {!expired && <AppButton label={t('auth.mfa.submit')} onPress={submit} loading={submitting} />}
    </AuthFrame>
  );
}
