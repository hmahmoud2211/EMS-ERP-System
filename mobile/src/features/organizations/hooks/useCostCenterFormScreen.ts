import { router } from 'expo-router';

import { ROUTES } from '@/config/routes';
import { useRecordForm } from '@/hooks/useRecordForm';
import { useStatusActions } from '@/hooks/useStatusActions';
import { useLocalizedName } from '@/localization';
import { usePermissions } from '@/permissions';
import { orNull } from '@/validation/fields';

import { type CostCenterRead, costCentersApi } from '../api/structureApi';
import { type CostCenterValues, createCostCenterSchema } from '../schemas/structureSchemas';
import { costCenters, departments } from './useStructureQueries';
import { useCostCenterSource } from './useStructureSources';

const MANAGE = 'organizations.cost_centers.manage';
const EMPTY: CostCenterValues = { code: '', name_en: '', name_ar: '', parent_id: null };

const toValues = (center: CostCenterRead): CostCenterValues => ({
  code: center.code,
  name_en: center.name_en ?? '',
  name_ar: center.name_ar ?? '',
  parent_id: center.parent?.id ?? null,
});

const toBody = (values: CostCenterValues) => ({
  ...values,
  name_en: orNull(values.name_en),
  name_ar: orNull(values.name_ar),
});

function backToTree() {
  if (router.canGoBack()) router.back();
  else router.replace(ROUTES.costCenters);
}

/** A new cost center, or one's names, place, and status. */
export function useCostCenterFormScreen() {
  const name = useLocalizedName();
  const { can } = usePermissions();
  const form = useRecordForm({
    param: 'costCenterId',
    permissions: { create: MANAGE, update: MANAGE },
    useRecord: costCenters.useOne,
    send: { create: costCentersApi.create, update: costCentersApi.update },
    // Departments show their cost center's name.
    refresh: [costCenters.keys.all, departments.keys.all],
    schema: createCostCenterSchema,
    empty: EMPTY,
    toValues,
    toBody,
    apiFields: Object.keys(EMPTY) as (keyof CostCenterValues)[],
    titles: {
      create: 'organizations.costCenters.new',
      update: 'organizations.costCenters.edit',
      created: 'records.done.created',
      saved: 'records.done.saved',
    },
    onSaved: backToTree,
  });
  const { record } = form;
  const actions = useStatusActions({
    api: costCentersApi,
    refresh: costCenters.keys.all,
    record,
    name: record ? name(record.name_en, record.name_ar) : '',
    allowed: can(MANAGE),
    deletable: true,
    onDeleted: backToTree,
  });
  return {
    screen: { ...form.screen, actions },
    control: form.form.control,
    parents: useCostCenterSource(),
    parentLabel: record?.parent ? name(record.parent.name_en, record.parent.name_ar) : null,
  };
}
