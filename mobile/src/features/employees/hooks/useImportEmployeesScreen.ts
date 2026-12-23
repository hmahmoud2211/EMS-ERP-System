import { router } from 'expo-router';
import { useTranslation } from 'react-i18next';
import { Share } from 'react-native';

import { ROUTES } from '@/config/routes';
import { useFileImport } from '@/hooks/useFileImport';
import { useFormatters } from '@/localization';
import { usePermissions } from '@/permissions';

import { type ImportCheckRead, importsApi } from '../api/importsApi';
import {
  CONTRACT_COLUMNS,
  EMPLOYEE_COLUMNS,
  type ImportColumn,
  REQUIRED_COLUMNS,
} from '../constants/importColumns';
import { directory, employees } from './useEmployeeQueries';

/** A file of employees (D-112): it is checked as soon as it is there, and imported only once
 * nothing is wrong with it. */
export function useImportEmployeesScreen() {
  const { t } = useTranslation();
  const format = useFormatters();
  const { can } = usePermissions();
  const contracts = can('employees.contracts.manage');
  const counts = (found: ImportCheckRead) => ({
    employees: format.number(found.employees),
    contracts: format.number(found.contracts),
  });
  const file = useFileImport({
    name: 'employee-import',
    api: importsApi,
    hasProblems: 'employees.import_has_problems',
    refresh: [employees.keys.all, directory.keys.all],
    confirm: (found) => ({
      title: t('employees.import.confirmTitle'),
      message: t('employees.import.confirmMessage', counts(found)),
      confirmLabel: t('imports.run'),
    }),
    done: t('employees.import.done'),
    onDone: () => router.replace(ROUTES.employees),
  });
  return {
    screen: {
      title: t('employees.import.title'),
      allowed: can('employees.create'),
      onSave: file.start,
      saveLabel: t('imports.run'),
      readOnly: !file.ready,
      saving: file.sending,
      // Nothing typed is lost with the file, which is on the device.
      unsaved: false,
    },
    control: file.control,
    check: file.check,
    ready: (found: ImportCheckRead) => t('employees.import.counts', counts(found)),
    columns: {
      message: t('employees.import.prepareMessage'),
      groups: [
        { columns: EMPLOYEE_COLUMNS },
        ...(contracts
          ? [{ title: t('employees.import.contractColumns'), columns: CONTRACT_COLUMNS }]
          : []),
      ],
      required: REQUIRED_COLUMNS,
      describe: (column: ImportColumn) => t(`employees.import.columns.${column}`),
      /** To send to a computer: pasted into a sheet, each heading is in a cell of its own. */
      onShare: () => {
        const headings = [...EMPLOYEE_COLUMNS, ...(contracts ? CONTRACT_COLUMNS : [])];
        void Share.share({ message: headings.join('\t') });
      },
    },
  };
}
