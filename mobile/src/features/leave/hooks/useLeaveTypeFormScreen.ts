import { useMemo } from 'react';
import { useWatch } from 'react-hook-form';

import { ROUTES } from '@/config/routes';
import { useRecordForm } from '@/hooks/useRecordForm';
import { useRecordOption } from '@/hooks/useRecordOption';
import { useStatusActions } from '@/hooks/useStatusActions';
import { goBack } from '@/navigation/goBack';
import { usePermissions } from '@/permissions';

import { leaveTypesApi } from '../api/setUpApi';
import { createTypeSchema, type TypeValues } from '../schemas/setUpSchemas';
import { EMPTY_TYPE, toTypeBody, toTypeValues } from '../utils/setUpValues';
import { useLeaveText } from './useLeaveText';
import { AFTER_RULES_CHANGE, leaveTypes, MANAGE_TYPES } from './useSetUpQueries';

type TypeBody = ReturnType<typeof toTypeBody>;

const send = {
  create: leaveTypesApi.create,
  // How it counts stays: the balances were counted by it.
  update: (
    id: string,
    {
      has_balance: _balance,
      also_deducts_from_id: _other,
      day_count: _count,
      ...changes
    }: TypeBody & { version: number },
  ) => leaveTypesApi.update(id, changes),
};

/** A new kind of leave, or one's names and what may still change about it (D-107). */
export function useLeaveTypeFormScreen() {
  const text = useLeaveText();
  const toOption = useRecordOption();
  const { can } = usePermissions();
  const done = () => goBack(ROUTES.leaveTypes);
  const { form, record, editing, screen } = useRecordForm({
    param: 'leaveTypeId',
    permissions: { create: MANAGE_TYPES, update: MANAGE_TYPES },
    useRecord: leaveTypes.useOne,
    send,
    refresh: AFTER_RULES_CHANGE,
    schema: createTypeSchema,
    empty: EMPTY_TYPE,
    toValues: toTypeValues,
    toBody: toTypeBody,
    apiFields: Object.keys(EMPTY_TYPE) as (keyof TypeValues)[],
    titles: {
      create: 'leave.types.new',
      update: 'leave.types.edit',
      created: 'records.done.created',
      saved: 'records.done.saved',
    },
    onSaved: done,
  });
  const also = leaveTypes.useOne(record?.also_deducts_from_id);
  return {
    screen: {
      ...screen,
      actions: useStatusActions({
        api: leaveTypesApi,
        refresh: leaveTypes.keys.all,
        record,
        name: record ? text.type(record) : '',
        allowed: can(MANAGE_TYPES),
        deletable: true,
        onDeleted: done,
      }),
    },
    control: form.control,
    /** The type being edited, whose way of counting is only shown. */
    fixed: editing ? record : null,
    alsoDeducts: also.data ? text.type(also.data) : null,
    hasBalance: useWatch({ control: form.control, name: 'has_balance' }),
    deductible: useMemo(
      () => leaveTypes.source(toOption, { status: 'active', has_balance: true }),
      [toOption],
    ),
  };
}
