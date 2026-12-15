import { useTranslation } from 'react-i18next';
import { Linking } from 'react-native';

import { useToast } from '@/components';
import { useApiForm } from '@/validation/useApiForm';

import { createMfaPasswordFormSchema, createTotpCodeFormSchema } from '../schemas/mfaFormSchemas';
import { groupSecret } from '../utils/groupSecret';
import { useConfirmTotpMutation, useStartTotpMutation } from './useMfaMutations';

/**
 * Setting up an authenticator app (SECURITY §3.2): the password, then the secret to add to the
 * app (by its setup link or by hand: no QR code, D-083), then a first code. The recovery codes
 * that turning it on returns are shown once.
 */
export function useMfaSetup() {
  const { t } = useTranslation();
  const toast = useToast();
  const start = useStartTotpMutation();
  const confirm = useConfirmTotpMutation();
  const passwordForm = useApiForm({
    schema: createMfaPasswordFormSchema,
    defaultValues: { current_password: '' },
    apiFields: ['current_password'],
  });
  const codeForm = useApiForm({
    schema: createTotpCodeFormSchema,
    defaultValues: { code: '' },
    apiFields: ['code'],
  });
  const submitPassword = passwordForm.submitWith(async ({ current_password }) => {
    await start.mutateAsync(current_password);
    passwordForm.form.reset();
  });
  const submitCode = codeForm.submitWith(async ({ code }) => {
    await confirm.mutateAsync(code);
    codeForm.form.reset();
  });
  const enrollment = start.data;
  return {
    password: {
      control: passwordForm.form.control,
      submit: () => void submitPassword(),
      submitting: start.isPending,
      formError: passwordForm.formError,
    },
    key: enrollment && {
      secret: groupSecret(enrollment.secret),
      openApp: () =>
        void Linking.openURL(enrollment.otpauth_uri).catch(() =>
          toast(t('security.mfa.noAuthenticator')),
        ),
    },
    code: {
      control: codeForm.form.control,
      submit: () => void submitCode(),
      submitting: confirm.isPending,
      formError: codeForm.formError,
    },
    recoveryCodes: confirm.data?.recovery_codes ?? null,
    /** Forgets the secret and the codes once the user has saved them. */
    finish: () => {
      start.reset();
      confirm.reset();
    },
  };
}
