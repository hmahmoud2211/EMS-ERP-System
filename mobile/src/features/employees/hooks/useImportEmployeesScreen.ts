import { useTranslation } from 'react-i18next';

import { ROUTES } from '@/config/routes';
import { useImportScreen } from '@/hooks/useImportScreen';
import { useFormatters } from '@/localization';
import { usePermissions } from '@/permissions';

import { type ImportCheckRead, importsApi } from '../api/importsApi';
import { IMPORT } from '../constants/choices';
import {
  CONTRACT_COLUMNS,
  EMPLOYEE_COLUMNS,
  type ImportColumn,
  REQUIRED_COLUMNS,
} from '../constants/importColumns';
import { directory, employees } from './useEmployeeQueries';

/** A file of employees, and of their contracts for whoever manages those (D-112). */
export function useImportEmployeesScreen() {
  const { t } = useTranslation();
  const format = useFormatters();
  const { can } = usePermissions();
  const contracts = can('employees.contracts.manage');
  const counts = (found: ImportCheckRead) => ({
    employees: format.number(found.employees),
    contracts: format.number(found.contracts),
  });
  return useImportScreen({
    name: 'employee-import',
    api: importsApi,
    hasProblems: 'employees.import_has_problems',
    purpose: IMPORT,
    allowed: can('employees.create'),
    refresh: [employees.keys.all, directory.keys.all],
    list: ROUTES.employees,
    texts: {
      title: t('employees.import.title'),
      intro: t('employees.import.intro'),
      prepare: t('employees.import.prepareMessage'),
      advice: t('employees.import.problemsMessage'),
      confirmTitle: t('employees.import.confirmTitle'),
      done: t('employees.import.done'),
    },
    counts: (found) => t('employees.import.counts', counts(found)),
    confirmMessage: (found) => t('employees.import.confirmMessage', counts(found)),
    groups: [
      { columns: EMPLOYEE_COLUMNS },
      ...(contracts
        ? [{ title: t('employees.import.contractColumns'), columns: CONTRACT_COLUMNS }]
        : []),
    ],
    required: REQUIRED_COLUMNS,
    describe: (column: ImportColumn) => t(`employees.import.columns.${column}`),
  });
}
