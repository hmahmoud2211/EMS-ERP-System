import { router } from 'expo-router';
import { useCallback } from 'react';
import { useTranslation } from 'react-i18next';

import { ROUTES } from '@/config/routes';
import { useRecordForm } from '@/hooks/useRecordForm';
import { goBack } from '@/navigation/goBack';

import { type EmployeeRead, employeesApi } from '../api/employeesApi';
import { createEmployeeSchema } from '../schemas/employeeFormSchema';
import {
  EMPLOYEE_FIELDS,
  EMPTY_EMPLOYEE,
  toEmployeeBody,
  toEmployeeValues,
} from '../utils/employeeValues';
import { useEmployeeFields } from './useEmployeeFields';
import { directory, employees } from './useEmployeeQueries';

function afterSave(employee: EmployeeRead, created: boolean) {
  const page = { pathname: ROUTES.employee, params: { employeeId: employee.id } };
  if (created) router.replace(page);
  else goBack(page);
}

/** A new employee record (`employees.create`), or one's details (`employees.update`). */
export function useEmployeeFormScreen() {
  const { t } = useTranslation();
  const photoName = t('employees.fields.photo');
  const toValues = useCallback(
    (employee: EmployeeRead) => toEmployeeValues(employee, photoName),
    [photoName],
  );
  const { form, record, screen } = useRecordForm({
    param: 'employeeId',
    permissions: { create: 'employees.create', update: 'employees.update' },
    useRecord: employees.useOne,
    send: { create: employeesApi.create, update: employeesApi.update },
    refresh: [employees.keys.all, directory.keys.all],
    schema: createEmployeeSchema,
    empty: EMPTY_EMPLOYEE,
    toValues,
    toBody: toEmployeeBody,
    apiFields: EMPLOYEE_FIELDS,
    titles: {
      create: 'employees.new',
      update: 'employees.edit',
      created: 'employees.done.created',
      saved: 'employees.done.saved',
    },
    onSaved: afterSave,
  });
  return { screen, fields: useEmployeeFields(form, record) };
}
