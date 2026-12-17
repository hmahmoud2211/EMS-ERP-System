import { useWatch } from 'react-hook-form';
import { useTranslation } from 'react-i18next';

import { ROUTES } from '@/config/routes';
import { useBranchSource } from '@/features/organizations';
import { useDeleteAction } from '@/hooks/useDeleteAction';
import { useRecordForm } from '@/hooks/useRecordForm';
import { goBack } from '@/navigation/goBack';
import { usePermissions } from '@/permissions';
import { addDays } from '@/utils/zonedTime';

import { type LeavePolicy, leavePoliciesApi } from '../api/setUpApi';
import { createPolicySchema, type PolicyValues } from '../schemas/setUpSchemas';
import { EMPTY_POLICY, type PolicyBody, toPolicyBody, toPolicyValues } from '../utils/setUpValues';
import { useLeaveText } from './useLeaveText';
import { usePolicyText } from './usePolicyText';
import {
  AFTER_RULES_CHANGE,
  leavePolicies,
  leaveTypes,
  MANAGE_POLICIES,
  useLeaveSettingsQuery,
} from './useSetUpQueries';

const done = () => goBack(ROUTES.leavePolicies);

/** Its type and its branch stay; and one that began before this leave year takes a last day,
 * and nothing else (D-107). */
function changesOf(
  { leave_type_id: _type, branch_id: _branch, ...changes }: PolicyBody & { version: number },
  yearStart: string,
) {
  const { starts_on: start, ends_on, version } = changes;
  return start < yearStart ? { ends_on, version } : changes;
}

/** A new policy of a type, or what may still change about one. */
export function useLeavePolicyFormScreen() {
  const { t } = useTranslation();
  const text = useLeaveText();
  const policy = usePolicyText();
  const { can } = usePermissions();
  const allowed = can(MANAGE_POLICIES);
  const settings = useLeaveSettingsQuery(allowed);
  const types = leaveTypes.useAll(allowed, { status: 'active' });
  const yearStart = settings.data?.current_year.starts_on ?? '';
  const { form, record, editing, screen } = useRecordForm({
    param: 'leavePolicyId',
    permissions: { create: MANAGE_POLICIES, update: MANAGE_POLICIES },
    useRecord: leavePolicies.useOne,
    send: {
      create: leavePoliciesApi.create,
      update: (id: string, body: PolicyBody & { version: number }) =>
        leavePoliciesApi.update(id, changesOf(body, yearStart)),
    },
    refresh: AFTER_RULES_CHANGE,
    schema: createPolicySchema,
    empty: EMPTY_POLICY,
    toValues: toPolicyValues,
    toBody: toPolicyBody,
    apiFields: Object.keys(EMPTY_POLICY) as (keyof PolicyValues)[],
    titles: {
      create: 'leave.policies.new',
      update: 'leave.policies.edit',
      created: 'records.done.created',
      saved: 'records.done.saved',
    },
    onSaved: done,
  });
  const { control, setValue } = form;
  const starts = useWatch({ control, name: 'starts_on' });
  const began = record !== undefined && record.starts_on < yearStart;
  const lastDay = yearStart && addDays(yearStart, -1);
  const actions = useDeleteAction({
    send: leavePoliciesApi.remove,
    refresh: AFTER_RULES_CHANGE,
    record: began ? null : record,
    name: record ? text.type(record.leave_type) : '',
    message: t('leave.policies.removeMessage'),
    onDeleted: done,
  });
  const type = record?.leave_type;
  return {
    screen: {
      ...screen,
      loading: screen.loading ?? waitingFor(settings) ?? waitingFor(types),
      // One that ended before this leave year has nothing left to change.
      readOnly: began && isOver(record, lastDay),
      actions,
    },
    control,
    /** A policy being edited, and what is only shown of it. */
    record:
      editing && record ? { type: type ? text.type(type) : '', place: policy.place(record) } : null,
    began: began ? record : null,
    types: (types.data ?? []).map((each) => ({ value: each.id, label: text.type(each) })),
    onType: (id: string) =>
      setValue('has_balance', types.data?.find((each) => each.id === id)?.has_balance ?? false),
    hasBalance: useWatch({ control, name: 'has_balance' }),
    branches: useBranchSource(),
    earliest: { start: yearStart, end: began ? lastDay : (starts ?? yearStart) },
  };
}

const isOver = ({ ends_on: end }: LeavePolicy, lastDay: string) => end !== null && end < lastDay;

function waitingFor<Query extends { data: unknown }>(query: Query): Query | null {
  return query.data === undefined ? query : null;
}
