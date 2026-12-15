import { useTranslation } from 'react-i18next';
import { Share } from 'react-native';

import { apiErrorMessage } from '@/api';
import { useToast } from '@/components';
import { useConfirm } from '@/hooks/useConfirm';
import { useSessionSummary } from '@/hooks/useSessionSummary';
import { isStepUpCancelled } from '@/hooks/useStepUp';
import { useFormatters } from '@/localization';

import { useDisableMfaMutation, useReplaceRecoveryCodesMutation } from './useMfaMutations';
import { useMfaSetup } from './useMfaSetup';
import { useMfaStatusQuery } from './useSecurityQueries';

/**
 * Two-step verification (SCREEN_INVENTORY §2): set it up, replace the recovery codes, or turn it
 * off. New recovery codes, from either, are shown until the user says they have saved them.
 */
export function useTwoStepScreen() {
  const { t } = useTranslation();
  const toast = useToast();
  const confirm = useConfirm();
  const format = useFormatters();
  const status = useMfaStatusQuery();
  const setup = useMfaSetup();
  const replace = useReplaceRecoveryCodesMutation();
  const disable = useDisableMfaMutation();
  const required = useSessionSummary()?.mfaEnrollmentRequired ?? false;
  const recoveryCodes = setup.recoveryCodes ?? replace.data?.recovery_codes ?? null;
  const report = (error: unknown) => {
    if (!isStepUpCancelled(error)) toast(apiErrorMessage(error, t));
  };
  const replaceCodes = async () => {
    const confirmed = await confirm({
      title: t('security.mfa.replaceTitle'),
      message: t('security.mfa.replaceMessage'),
      confirmLabel: t('security.mfa.replace'),
    });
    if (confirmed) replace.mutate(undefined, { onError: report });
  };
  const turnOff = async () => {
    const confirmed = await confirm({
      title: t('security.mfa.turnOffTitle'),
      message: t('security.mfa.turnOffMessage'),
      confirmLabel: t('security.mfa.turnOff'),
      destructive: true,
    });
    if (!confirmed) return;
    disable.mutate(undefined, {
      onSuccess: () => toast(t('security.mfa.turnedOff')),
      onError: report,
    });
  };
  return {
    status,
    codesLeft: status.data ? format.number(status.data.recovery_codes_left) : null,
    retry: () => void status.refetch(),
    required,
    setup,
    recoveryCodes,
    /** To a password manager or a note: the share sheet's choice, never the app's (D-083). */
    shareCodes: () => void Share.share({ message: recoveryCodes?.join('\n') ?? '' }),
    finishCodes: () => {
      setup.finish();
      replace.reset();
    },
    replaceCodes: () => void replaceCodes(),
    replacing: replace.isPending,
    turnOff: () => void turnOff(),
    turningOff: disable.isPending,
  };
}
