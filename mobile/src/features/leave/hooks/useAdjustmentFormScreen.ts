import { useLocalSearchParams } from 'expo-router';
import { useTranslation } from 'react-i18next';

import { normalDecimal, useToast } from '@/components';
import { isStepUpCancelled } from '@/hooks/useStepUp';
import { useStepUpMutation } from '@/hooks/useStepUpMutation';
import { useToday } from '@/hooks/useToday';
import { goBack } from '@/navigation/goBack';
import { usePermissions } from '@/permissions';
import { useApiForm } from '@/validation/useApiForm';

import { adjustBalance } from '../api/leaveApi';
import {
  ADJUSTMENT_API_NAMES,
  type AdjustmentValues,
  createAdjustmentSchema,
} from '../schemas/leaveSchemas';
import { AFTER_BALANCE_CHANGE, useBalancesQuery } from './useLeaveQueries';
import { useLeaveText } from './useLeaveText';
import { leaveTypes } from './useSetUpQueries';

/** Days given to somebody's balance, or taken from it (D-107), such as what they had before the
 * system. It counts from a day of this leave year, today at the latest. */
export function useAdjustmentFormScreen() {
  const { t } = useTranslation();
  const toast = useToast();
  const text = useLeaveText();
  const today = useToday();
  const { can } = usePermissions();
  const { employeeId = '' } = useLocalSearchParams<{ employeeId: string }>();
  const allowed = can('leave.balances.adjust');
  const account = useBalancesQuery(employeeId, allowed && employeeId !== '');
  const types = leaveTypes.useAll(allowed, { status: 'active', has_balance: true });
  const adjust = useStepUpMutation(adjustBalance, AFTER_BALANCE_CHANGE);
  const { form, formError, submitWith, unsaved } = useApiForm<AdjustmentValues>({
    schema: createAdjustmentSchema,
    defaultValues: {
      leave_type_id: null,
      effective_on: today,
      direction: 'give',
      days: '',
      reason: '',
    },
    apiFields: ADJUSTMENT_API_NAMES,
  });
  const save = submitWith(async (values) => {
    const days = normalDecimal(values.days);
    await adjust.mutateAsync({
      employee_id: employeeId,
      leave_type_id: values.leave_type_id ?? '',
      effective_on: values.effective_on ?? '',
      days: values.direction === 'take' ? `-${days}` : days,
      reason: values.reason,
    });
    toast(t('leave.adjustments.saved'));
    goBack();
  }, isStepUpCancelled);
  return {
    control: form.control,
    employee: account.data ? text.employee(account.data.employee) : '',
    types: (types.data ?? []).map((type) => ({ value: type.id, label: text.type(type) })),
    earliest: account.data?.year.starts_on,
    latest: today,
    screen: {
      title: t('leave.adjustments.new'),
      allowed,
      loading: !account.data ? account : types.data ? null : types,
      onSave: () => void save(),
      saving: adjust.isPending,
      unsaved,
      formError,
    },
  };
}
