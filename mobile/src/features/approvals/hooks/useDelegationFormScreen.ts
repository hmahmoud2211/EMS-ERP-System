import { router } from 'expo-router';
import { useTranslation } from 'react-i18next';

import { useToast } from '@/components';
import { usePeopleSource } from '@/features/employees';
import { isStepUpCancelled } from '@/hooks/useStepUp';
import { useStepUpMutation } from '@/hooks/useStepUpMutation';
import { useLocalizedName, useTimeZone } from '@/localization';
import { usePermissions } from '@/permissions';
import { useApiForm } from '@/validation/useApiForm';

import { delegationsApi } from '../api/approvalsApi';
import {
  createDelegationSchema,
  EMPTY_DELEGATION,
  toDelegationBody,
} from '../utils/delegationValues';
import { approvalTasks, delegations, useRequestCatalogQuery } from './useApprovalQueries';

/** A new delegation: to whom, for which days, and for every request or one type. */
export function useDelegationFormScreen() {
  const { t } = useTranslation();
  const toast = useToast();
  const name = useLocalizedName();
  const timeZone = useTimeZone();
  const people = usePeopleSource();
  const { can } = usePermissions();
  const manages = can('approvals.delegations.manage');
  const allowed = (can('approvals.tasks.act') || manages) && can('employees.directory.view');
  const types = useRequestCatalogQuery(allowed && can('approvals.requests.create'));
  const create = useStepUpMutation(delegationsApi.create, [
    delegations.keys.all,
    approvalTasks.keys.all,
  ]);
  const { form, formError, submitWith, unsaved } = useApiForm({
    schema: createDelegationSchema,
    defaultValues: EMPTY_DELEGATION,
    apiFields: ['delegator_user_id', 'delegate_user_id', 'request_type_id'],
  });
  const save = submitWith(async (values) => {
    await create.mutateAsync(toDelegationBody(values, timeZone));
    toast(t('approvals.delegations.created'));
    if (router.canGoBack()) router.back();
  }, isStepUpCancelled);
  return {
    screen: {
      title: t('approvals.delegations.new'),
      allowed,
      onSave: () => void save(),
      saving: form.formState.isSubmitting,
      unsaved,
      formError,
    },
    control: form.control,
    people,
    /** Only whoever manages delegations may set one up for someone else. */
    manages,
    /** Every request, or one of the types the user knows. */
    types: [
      { value: '', label: t('approvals.delegations.everyType') },
      ...(types.data ?? []).map((type) => ({
        value: type.id,
        label: name(type.name_en, type.name_ar),
      })),
    ],
  };
}
