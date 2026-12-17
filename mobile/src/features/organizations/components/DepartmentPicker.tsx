import { useTranslation } from 'react-i18next';

import { RecordPicker } from '@/components';

import type { useDepartmentFilter } from '../hooks/useDepartmentFilter';

/** Narrows a list to one department; nothing for whoever can't see the departments. */
export function DepartmentPicker({
  picker,
}: {
  picker: ReturnType<typeof useDepartmentFilter>['picker'];
}) {
  const { t } = useTranslation();
  if (!picker) return null;
  return (
    <RecordPicker
      {...picker}
      label={t('organizations.departments.one')}
      placeholder={t('organizations.departments.all')}
      clearable
    />
  );
}
