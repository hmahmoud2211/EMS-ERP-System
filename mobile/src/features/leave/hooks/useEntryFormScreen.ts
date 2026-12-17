import { router, useLocalSearchParams } from 'expo-router';
import { useWatch } from 'react-hook-form';
import { useTranslation } from 'react-i18next';

import { useToast } from '@/components';
import { ROUTES } from '@/config/routes';
import { useEmployeeSource } from '@/features/employees';
import { isStepUpCancelled } from '@/hooks/useStepUp';
import { useStepUpMutation } from '@/hooks/useStepUpMutation';
import { usePermissions } from '@/permissions';
import { withRenamedFields } from '@/validation/renameApiFields';
import { useApiForm } from '@/validation/useApiForm';

import { enterLeave } from '../api/leaveApi';
import {
  createEntrySchema,
  ENTRY_API_NAMES,
  type EntryValues,
  leaveField,
} from '../schemas/leaveSchemas';
import { EMPTY_ENTRY, type EntryBody, toEntryBody } from '../utils/leaveValues';
import { AFTER_LEAVE_CHANGE, useBalancesQuery } from './useLeaveQueries';
import { useLeaveSpan } from './useLeaveSpan';
import { useLeaveText } from './useLeaveText';
import { leaveTypes } from './useSetUpQueries';

/** Leave that HR enters for somebody, such as after a call in the morning (D-107): it counts at
 * once. The route may name the employee. */
export function useEntryFormScreen() {
  const { t } = useTranslation();
  const toast = useToast();
  const text = useLeaveText();
  const { can } = usePermissions();
  const { employeeId = null } = useLocalSearchParams<{ employeeId?: string }>();
  const allowed = can('leave.requests.manage');
  const query = leaveTypes.useAll(allowed, { status: 'active' });
  const types = query.data ?? [];
  const account = useBalancesQuery(employeeId, allowed && employeeId !== null);
  const send = useStepUpMutation(
    (body: EntryBody, headers) => withRenamedFields(enterLeave(body, headers), leaveField),
    AFTER_LEAVE_CHANGE,
  );
  const { form, formError, submitWith, unsaved } = useApiForm<EntryValues>({
    schema: createEntrySchema,
    defaultValues: { ...EMPTY_ENTRY, employee_id: employeeId },
    apiFields: ENTRY_API_NAMES,
  });
  const { control, setValue } = form;
  const values = useWatch({ control }) as EntryValues;
  const save = submitWith(async (entry) => {
    const saved = await send.mutateAsync(toEntryBody(entry, types));
    toast(t('leave.entries.saved'));
    router.replace({ pathname: ROUTES.leaveRequest, params: { leaveRequestId: saved.id } });
  }, isStepUpCancelled);
  return {
    control,
    span: useLeaveSpan({
      values,
      types,
      setEnd: (date) => setValue('ends_on', date, { shouldValidate: true }),
    }),
    employees: useEmployeeSource(),
    /** Whose it is, where the route says. */
    employee: employeeId !== null && account.data ? text.employee(account.data.employee) : null,
    screen: {
      title: t('leave.entries.new'),
      allowed,
      loading: !query.data ? query : employeeId !== null && !account.data ? account : null,
      onSave: () => void save(),
      saving: send.isPending,
      unsaved,
      formError,
    },
  };
}
