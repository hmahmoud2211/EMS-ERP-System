import { useTranslation } from 'react-i18next';

import {
  AppButton,
  AppCard,
  AppText,
  FormErrorMessage,
  FormTextField,
  LtrText,
} from '@/components';

import type { useMfaSetup } from '../hooks/useMfaSetup';

export interface MfaSetupCardProps {
  setup: ReturnType<typeof useMfaSetup>;
}

/** The steps of setting up an authenticator app: the password, then the key and a first code. */
export function MfaSetupCard({ setup }: MfaSetupCardProps) {
  const { t } = useTranslation();
  const { password, key, code } = setup;
  if (!key) {
    return (
      <AppCard title={t('security.mfa.setupTitle')}>
        <AppText>{t('security.mfa.passwordStep')}</AppText>
        <FormTextField
          control={password.control}
          name="current_password"
          label={t('auth.password.current')}
          required
          secureTextEntry
          autoComplete="current-password"
          textContentType="password"
          onSubmitEditing={password.submit}
        />
        {password.formError && <FormErrorMessage message={password.formError} />}
        <AppButton
          label={t('security.mfa.continue')}
          onPress={password.submit}
          loading={password.submitting}
        />
      </AppCard>
    );
  }
  return (
    <>
      <AppCard title={t('security.mfa.keyTitle')}>
        <AppText>{t('security.mfa.keyStep')}</AppText>
        <AppButton
          label={t('security.mfa.openApp')}
          onPress={key.openApp}
          variant="secondary"
          icon="open-in-new"
        />
        <AppText tone="secondary">{t('security.mfa.keyByHand')}</AppText>
        <LtrText variant="subtitle" selectable accessibilityLabel={t('security.mfa.keyLabel')}>
          {key.secret}
        </LtrText>
      </AppCard>
      <AppCard title={t('security.mfa.codeTitle')}>
        <FormTextField
          control={code.control}
          name="code"
          label={t('security.mfa.code')}
          helper={t('security.mfa.codeHelper')}
          required
          keyboardType="number-pad"
          textContentType="oneTimeCode"
          autoComplete="one-time-code"
          maxLength={6}
          ltr
          onSubmitEditing={code.submit}
        />
        {code.formError && <FormErrorMessage message={code.formError} />}
        <AppButton
          label={t('security.mfa.turnOn')}
          onPress={code.submit}
          loading={code.submitting}
        />
      </AppCard>
    </>
  );
}
