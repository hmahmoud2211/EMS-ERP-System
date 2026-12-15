import { router } from 'expo-router';

import { ROUTES } from '@/config/routes';
import { useRecordForm } from '@/hooks/useRecordForm';
import { useLocalizedName } from '@/localization';
import { orNull } from '@/validation/fields';

import { type DepartmentRead, departmentsApi } from '../api/structureApi';
import { createDepartmentSchema, type DepartmentValues } from '../schemas/structureSchemas';
import { departments } from './useStructureQueries';
import { useBranchSource, useCostCenterSource, useDepartmentSource } from './useStructureSources';

const MANAGE = 'organizations.departments.manage';

const EMPTY: DepartmentValues = {
  code: '',
  name_en: '',
  name_ar: '',
  branch_id: null,
  parent_id: null,
  cost_center_id: null,
};

function toValues(department: DepartmentRead): DepartmentValues {
  return {
    code: department.code,
    name_en: department.name_en ?? '',
    name_ar: department.name_ar ?? '',
    branch_id: department.branch?.id ?? null,
    parent_id: department.parent?.id ?? null,
    cost_center_id: department.cost_center?.id ?? null,
  };
}

function toBody(values: DepartmentValues) {
  return { ...values, name_en: orNull(values.name_en), name_ar: orNull(values.name_ar) };
}

/** A saved new department opens; an edited one goes back to where it was opened. */
function afterSave(department: DepartmentRead, created: boolean) {
  const params = { departmentId: department.id };
  if (created) router.replace({ pathname: ROUTES.department, params });
  else if (router.canGoBack()) router.back();
  else router.replace({ pathname: ROUTES.department, params });
}

/** A new department, or a department's names and place (`organizations.departments.manage`). */
export function useDepartmentFormScreen() {
  const name = useLocalizedName();
  const branches = useBranchSource();
  const parents = useDepartmentSource();
  const form = useRecordForm({
    param: 'departmentId',
    permissions: { create: MANAGE, update: MANAGE },
    useRecord: departments.useOne,
    send: { create: departmentsApi.create, update: departmentsApi.update },
    refresh: [departments.keys.all],
    schema: createDepartmentSchema,
    empty: EMPTY,
    toValues,
    toBody,
    apiFields: Object.keys(EMPTY) as (keyof DepartmentValues)[],
    titles: {
      create: 'organizations.departments.new',
      update: 'organizations.departments.edit',
      created: 'records.done.created',
      saved: 'records.done.saved',
    },
    onSaved: afterSave,
  });
  const { record } = form;
  const center = record?.cost_center;
  return {
    ...form.screen,
    control: form.form.control,
    branches,
    parents,
    costCenters: useCostCenterSource(),
    costCenterLabel: center ? name(center.name_en, center.name_ar) : null,
    branchLabel: record?.branch ? name(record.branch.name_en, record.branch.name_ar) : null,
    parentLabel: record?.parent ? name(record.parent.name_en, record.parent.name_ar) : null,
  };
}
