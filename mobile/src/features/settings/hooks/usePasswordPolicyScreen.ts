import { useMemo } from 'react';
import { useTranslation } from 'react-i18next';

import { useToast } from '@/components';
import { isStepUpCancelled } from '@/hooks/useStepUp';
import { useStepUpMutation } from '@/hooks/useStepUpMutation';
import { usePermissions } from '@/permissions';
import { useApiForm } from '@/validation/useApiForm';

import { settingsApi } from '../api/settingsApi';
import {
  EMPTY_POLICY,
  passwordPolicySchema,
  POLICY_FIELDS,
  toPolicyBody,
  toPolicyValues,
} from '../schemas/passwordPolicySchema';
import { refreshAfter, settingsKeys, usePasswordPolicyQuery } from './useSettingsQueries';

/**
 * The organization's password and sign-in rules (SECURITY §3.1, §3.9). Saving replaces the whole
 * policy after a recent sign-in; a reader without the manage grant sees it and can't change it.
 */
export function usePasswordPolicyScreen() {
  const { t } = useTranslation();
  const toast = useToast();
  const { can } = usePermissions();
  const allowed = can('settings.view');
  const editable = can('settings.password_policy.manage');
  const query = usePasswordPolicyQuery(allowed);
  // The policy can require MFA of the user too, which the bootstrap says.
  const replace = useStepUpMutation(
    settingsApi.replacePasswordPolicy,
    refreshAfter(settingsKeys.passwordPolicy),
  );
  const values = useMemo(() => (query.data ? toPolicyValues(query.data) : undefined), [query.data]);
  const { form, formError, submitWith, unsaved } = useApiForm({
    schema: passwordPolicySchema,
    defaultValues: EMPTY_POLICY,
    values,
    apiFields: POLICY_FIELDS,
  });
  const save = submitWith(async (input) => {
    await replace.mutateAsync(toPolicyBody(input));
    toast(t('settings.policy.saved'));
  }, isStepUpCancelled);
  return {
    control: form.control,
    editable,
    customized: query.data?.customized ?? true,
    screen: {
      title: t('settings.policy.title'),
      allowed,
      loading: query.data ? null : query,
      readOnly: !editable,
      onSave: () => void save(),
      saving: replace.isPending,
      unsaved,
      formError,
    },
  };
}
