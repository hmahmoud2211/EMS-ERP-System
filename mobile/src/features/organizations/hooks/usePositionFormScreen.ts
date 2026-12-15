import { router } from 'expo-router';

import { ROUTES } from '@/config/routes';
import { useRecordForm } from '@/hooks/useRecordForm';
import { useStatusActions } from '@/hooks/useStatusActions';
import { useLocalizedName } from '@/localization';
import { usePermissions } from '@/permissions';
import { orNull } from '@/validation/fields';

import { type PositionRead, positionsApi } from '../api/structureApi';
import { createPositionSchema, type PositionValues } from '../schemas/structureSchemas';
import { positions } from './useStructureQueries';
import { useDepartmentSource } from './useStructureSources';

const MANAGE = 'organizations.positions.manage';

const EMPTY: PositionValues = {
  code: '',
  title_en: '',
  title_ar: '',
  grade: '',
  department_id: null,
};

function toValues(position: PositionRead): PositionValues {
  return {
    code: position.code,
    title_en: position.title_en ?? '',
    title_ar: position.title_ar ?? '',
    grade: position.grade ?? '',
    department_id: position.department?.id ?? null,
  };
}

function toBody(values: PositionValues) {
  return {
    code: values.code,
    title_en: orNull(values.title_en),
    title_ar: orNull(values.title_ar),
    grade: orNull(values.grade),
    department_id: values.department_id,
  };
}

function backToList() {
  if (router.canGoBack()) router.back();
  else router.replace(ROUTES.positions);
}

/** A new job position, or a position's details and status (`organizations.positions.manage`). */
export function usePositionFormScreen() {
  const name = useLocalizedName();
  const { can } = usePermissions();
  const departments = useDepartmentSource();
  const form = useRecordForm({
    param: 'positionId',
    permissions: { create: MANAGE, update: MANAGE },
    useRecord: positions.useOne,
    send: { create: positionsApi.create, update: positionsApi.update },
    refresh: [positions.keys.all],
    schema: createPositionSchema,
    empty: EMPTY,
    toValues,
    toBody,
    apiFields: Object.keys(EMPTY) as (keyof PositionValues)[],
    titles: {
      create: 'organizations.positions.new',
      update: 'organizations.positions.edit',
      created: 'records.done.created',
      saved: 'records.done.saved',
    },
    onSaved: backToList,
  });
  const { record } = form;
  const actions = useStatusActions({
    api: positionsApi,
    refresh: positions.keys.all,
    record,
    name: record ? name(record.title_en, record.title_ar) : '',
    allowed: can(MANAGE),
    deletable: true,
    onDeleted: backToList,
  });
  const department = record?.department;
  return {
    ...form.screen,
    actions,
    control: form.form.control,
    departments,
    departmentLabel: department ? name(department.name_en, department.name_ar) : null,
  };
}
