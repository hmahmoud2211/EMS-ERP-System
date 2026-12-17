import { router } from 'expo-router';
import { useWatch } from 'react-hook-form';
import { useTranslation } from 'react-i18next';

import { ROUTES } from '@/config/routes';
import { useRequestTypeChoice } from '@/features/approvals';
import { useDebouncedValue } from '@/hooks/useDebouncedValue';
import { useRecordForm } from '@/hooks/useRecordForm';
import { useFormatters } from '@/localization';
import { goBack } from '@/navigation/goBack';
import { usePermissions } from '@/permissions';
import { withRenamedFields } from '@/validation/renameApiFields';

import { leaveRequestsApi } from '../api/leaveApi';
import {
  createLeaveSchema,
  LEAVE_API_NAMES,
  leaveField,
  type LeaveValues,
} from '../schemas/leaveSchemas';
import {
  EMPTY_LEAVE,
  type LeaveBody,
  toLeaveBody,
  toLeaveValues,
  toPreviewBody,
} from '../utils/leaveValues';
import {
  AFTER_LEAVE_CHANGE,
  leaveRequests,
  useLeavePreviewQuery,
  useOwnBalancesQuery,
} from './useLeaveQueries';
import { useLeaveSpan } from './useLeaveSpan';

const LEAVE_REQUEST = 'leave.request';

const send = {
  create: (body: LeaveBody, headers?: Record<string, string>) =>
    withRenamedFields(leaveRequestsApi.create(body, headers), leaveField),
  // A returned one keeps its request type.
  update: (
    id: string,
    { request_type_id: _requestType, ...body }: LeaveBody & { version: number },
  ) => withRenamedFields(leaveRequestsApi.act(id, 'resubmit', body), leaveField),
};

/** Leave to ask for, or to change once it was returned, with what it would come to (D-107). */
export function useLeaveFormScreen() {
  const { t } = useTranslation();
  const format = useFormatters();
  const { moduleOn } = usePermissions();
  const allowed = moduleOn('leave');
  const account = useOwnBalancesQuery(allowed);
  // A type without a policy today can't be asked for.
  const offered = account.data?.balances.filter(({ terms }) => terms !== null) ?? [];
  const types = offered.map((balance) => balance.leave_type);
  const { form, record, editing, screen } = useRecordForm({
    param: 'leaveRequestId',
    permissions: null,
    useRecord: leaveRequests.useOne,
    send,
    refresh: AFTER_LEAVE_CHANGE,
    schema: createLeaveSchema,
    empty: EMPTY_LEAVE,
    toValues: toLeaveValues,
    toBody: (values: LeaveValues) => toLeaveBody(values, types),
    apiFields: LEAVE_API_NAMES,
    titles: {
      create: 'leave.requests.new',
      update: 'leave.requests.edit',
      created: 'approvals.records.sent',
      saved: 'approvals.records.sent',
    },
    onSaved: ({ id }, created) => {
      if (!created) return goBack();
      router.replace({ pathname: ROUTES.leaveRequest, params: { leaveRequestId: id } });
    },
  });
  const { control, setValue } = form;
  const values = useWatch({ control }) as LeaveValues;
  const terms = offered.find(({ leave_type: type }) => type.id === values.leave_type_id)?.terms;
  const span = useLeaveSpan({
    values,
    types,
    earliest: terms?.earliest_start,
    setEnd: (date) => setValue('ends_on', date, { shouldValidate: true }),
  });
  const asked = toPreviewBody(values, span.halfDays, record?.id ?? null);
  // A day typed quickly after another asks once; the body is the same text while nothing changed.
  const settled = useDebouncedValue(asked && JSON.stringify(asked));
  const preview = useLeavePreviewQuery(settled === null ? null : JSON.parse(settled));
  const after = terms?.document_after_days ?? null;
  return {
    screen: {
      ...screen,
      allowed,
      loading: screen.loading ?? (account.data ? null : account),
      saveLabel: t('approvals.records.send'),
    },
    control,
    span,
    /** None until there is a leave to work out. */
    preview: asked ? preview : null,
    documentsHelper:
      after === null ? undefined : t('leave.documents.after', { days: format.days(`${after}`) }),
    types: useRequestTypeChoice(LEAVE_REQUEST, allowed && !editing).options,
    nothingToAsk: account.data !== undefined && types.length === 0,
  };
}
