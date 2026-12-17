import { useQuery } from '@tanstack/react-query';
import { router } from 'expo-router';
import { useForm, useWatch } from 'react-hook-form';
import { useTranslation } from 'react-i18next';
import { Share } from 'react-native';

import { isApiError } from '@/api';
import { ROUTES } from '@/config/routes';
import { useRecordAction } from '@/hooks/useRecordAction';
import { useFormatters } from '@/localization';
import { usePermissions } from '@/permissions';
import { uploadedIds, type UploadItem } from '@/utils/uploads';

import { importsApi } from '../api/importsApi';
import { CONTRACT_COLUMNS, EMPLOYEE_COLUMNS } from '../constants/importColumns';
import { directory, employees } from './useEmployeeQueries';

const HAS_PROBLEMS = 'employees.import_has_problems';

/** A file of employees (D-112): it is checked as soon as it is there, and imported only once
 * nothing is wrong with it. */
export function useImportEmployeesScreen() {
  const { t } = useTranslation();
  const format = useFormatters();
  const { can } = usePermissions();
  const contracts = can('employees.contracts.manage');
  const { control } = useForm<{ files: UploadItem[] }>({ defaultValues: { files: [] } });
  const [fileId = null] = uploadedIds(useWatch({ control, name: 'files' }));
  const check = useQuery({
    queryKey: ['employee-import', fileId],
    queryFn: ({ signal }) => importsApi.check(fileId ?? '', signal),
    enabled: fileId !== null,
    // Only the user asks again: it takes a while, and nothing changes the file.
    staleTime: Infinity,
    retry: false,
  });
  const { run, sending } = useRecordAction(
    async ({ file }: { file: string }, headers) => {
      try {
        await importsApi.run(file, headers);
      } catch (error) {
        // Something changed since the check, such as a department that was closed.
        if (isApiError(error) && error.code === HAS_PROBLEMS) void check.refetch();
        throw error;
      }
    },
    [employees.keys.all, directory.keys.all],
  );
  const found = check.data;
  const start = async () => {
    if (fileId === null || !found) return;
    const counts = {
      employees: format.number(found.employees),
      contracts: format.number(found.contracts),
    };
    const imported = await run({
      send: { file: fileId },
      confirm: {
        title: t('employees.import.confirmTitle'),
        message: t('employees.import.confirmMessage', counts),
        confirmLabel: t('employees.import.run'),
      },
      done: t('employees.import.done'),
    });
    if (imported) router.replace(ROUTES.employees);
  };
  return {
    screen: {
      title: t('employees.import.title'),
      allowed: can('employees.create'),
      onSave: () => void start(),
      saveLabel: t('employees.import.run'),
      readOnly: found?.issue_count !== 0,
      saving: sending,
      // Nothing typed is lost with the file, which is on the device.
      unsaved: false,
    },
    control,
    check: fileId === null ? null : check,
    contracts,
    /** To send to a computer: pasted into a sheet, each heading is in a cell of its own. */
    shareHeadings: () => {
      const headings = [...EMPLOYEE_COLUMNS, ...(contracts ? CONTRACT_COLUMNS : [])];
      void Share.share({ message: headings.join('\t') });
    },
  };
}
