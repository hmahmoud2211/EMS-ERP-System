import { useTranslation } from 'react-i18next';

import { ROUTES } from '@/config/routes';
import { useRecordForm } from '@/hooks/useRecordForm';
import { useRecordList } from '@/hooks/useRecordList';
import { useStatusActions } from '@/hooks/useStatusActions';
import { joinDetails, useLocalizedName } from '@/localization';
import { goBack } from '@/navigation/goBack';
import { usePermissions } from '@/permissions';
import { orNull } from '@/validation/fields';

import {
  type EmploymentTypeCreate,
  type EmploymentTypeRead,
  employmentTypesApi,
} from '../api/setupApi';
import { createEmploymentTypeSchema, type EmploymentTypeValues } from '../schemas/setupSchemas';
import { employmentTypes } from './useSetupQueries';

const MANAGE = 'employees.employment_types.manage';

/** The kinds of contracts, for whoever may see contracts; each opens in its form. */
export function useEmploymentTypesScreen() {
  const { t } = useTranslation();
  const name = useLocalizedName();
  return useRecordList<EmploymentTypeRead>({
    view: 'employees.contracts.view',
    useList: employmentTypes.useList,
    describe: (type) => ({
      title: name(type.name_en, type.name_ar),
      subtitle: joinDetails([type.code, type.requires_end_date && t('employees.types.needsEnd')]),
      inactive: type.status === 'inactive',
    }),
    open: { permission: MANAGE, route: ROUTES.employmentType, param: 'employmentTypeId' },
    create: { permission: MANAGE, route: ROUTES.newEmploymentType, label: 'employees.types.new' },
  });
}

const EMPTY: EmploymentTypeValues = {
  code: '',
  name_en: '',
  name_ar: '',
  requires_end_date: false,
};

const toValues = (type: EmploymentTypeRead): EmploymentTypeValues => ({
  code: type.code,
  name_en: type.name_en ?? '',
  name_ar: type.name_ar ?? '',
  requires_end_date: type.requires_end_date,
});

const toBody = (values: EmploymentTypeValues): EmploymentTypeCreate => ({
  ...values,
  name_en: orNull(values.name_en),
  name_ar: orNull(values.name_ar),
});

/** A new kind of contract, or one's name, rule, and status. */
export function useEmploymentTypeFormScreen() {
  const name = useLocalizedName();
  const { can } = usePermissions();
  const done = () => goBack(ROUTES.employmentTypes);
  const { form, record, screen } = useRecordForm({
    param: 'employmentTypeId',
    permissions: { create: MANAGE, update: MANAGE },
    useRecord: employmentTypes.useOne,
    send: { create: employmentTypesApi.create, update: employmentTypesApi.update },
    refresh: [employmentTypes.keys.all],
    schema: createEmploymentTypeSchema,
    empty: EMPTY,
    toValues,
    toBody,
    apiFields: Object.keys(EMPTY) as (keyof EmploymentTypeValues)[],
    titles: {
      create: 'employees.types.new',
      update: 'employees.types.edit',
      created: 'records.done.created',
      saved: 'records.done.saved',
    },
    onSaved: done,
  });
  const actions = useStatusActions({
    api: employmentTypesApi,
    refresh: employmentTypes.keys.all,
    record,
    name: record ? name(record.name_en, record.name_ar) : '',
    allowed: can(MANAGE),
    deletable: true,
    onDeleted: done,
  });
  return { screen: { ...screen, actions }, control: form.control };
}
