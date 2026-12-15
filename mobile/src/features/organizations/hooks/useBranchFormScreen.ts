import { router } from 'expo-router';

import { ROUTES } from '@/config/routes';
import { useRecordForm } from '@/hooks/useRecordForm';
import { useLocalizedName } from '@/localization';
import { usePermissions } from '@/permissions';
import { orNull } from '@/validation/fields';

import { type BranchRead, branchesApi } from '../api/structureApi';
import { type BranchValues, createBranchSchema } from '../schemas/structureSchemas';
import { useStatusActions } from './useStatusActions';
import { branches } from './useStructureQueries';

const MANAGE = 'organizations.branches.manage';

const EMPTY: BranchValues = {
  code: '',
  name_en: '',
  name_ar: '',
  address_line: '',
  city: '',
  region: '',
  country_code: '',
  phone: '',
  email: '',
  is_headquarters: false,
};

function toValues(branch: BranchRead): BranchValues {
  return {
    code: branch.code,
    name_en: branch.name_en ?? '',
    name_ar: branch.name_ar ?? '',
    address_line: branch.address_line ?? '',
    city: branch.city ?? '',
    region: branch.region ?? '',
    country_code: branch.country_code,
    phone: branch.phone ?? '',
    email: branch.email ?? '',
    is_headquarters: branch.is_headquarters,
  };
}

function toBody(values: BranchValues) {
  const country = orNull(values.country_code)?.toUpperCase();
  return {
    code: values.code,
    name_en: orNull(values.name_en),
    name_ar: orNull(values.name_ar),
    address_line: orNull(values.address_line),
    city: orNull(values.city),
    region: orNull(values.region),
    phone: orNull(values.phone),
    email: orNull(values.email),
    is_headquarters: values.is_headquarters,
    // Left empty, a new branch takes the organization's country; a branch always has one.
    ...(country ? { country_code: country } : {}),
  };
}

function backToList() {
  if (router.canGoBack()) router.back();
  else router.replace(ROUTES.branches);
}

/** A new branch, or a branch's details and status (`organizations.branches.manage`). */
export function useBranchFormScreen() {
  const name = useLocalizedName();
  const { can } = usePermissions();
  const form = useRecordForm({
    param: 'branchId',
    permissions: { create: MANAGE, update: MANAGE },
    useRecord: branches.useOne,
    send: { create: branchesApi.create, update: branchesApi.update },
    refresh: [branches.keys.all],
    schema: createBranchSchema,
    empty: EMPTY,
    toValues,
    toBody,
    apiFields: Object.keys(EMPTY) as (keyof BranchValues)[],
    titles: {
      create: 'organizations.branches.new',
      update: 'organizations.branches.edit',
      created: 'organizations.done.created',
      saved: 'organizations.done.saved',
    },
    onSaved: backToList,
  });
  const actions = useStatusActions({
    api: branchesApi,
    refresh: branches.keys.all,
    record: form.record,
    name: form.record ? name(form.record.name_en, form.record.name_ar) : '',
    allowed: can(MANAGE),
    deletable: true,
    onDeleted: backToList,
  });
  return { ...form.screen, actions, control: form.form.control };
}
