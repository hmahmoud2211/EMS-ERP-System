import { useTranslation } from 'react-i18next';

import { FormRecordPicker, FormScreen } from '@/components';

import { CodeAndNames } from '../components/CodeAndNames';
import { useDepartmentFormScreen } from '../hooks/useDepartmentFormScreen';

/** A new department, or a department: the route says which (`/new` or `/[departmentId]/edit`). */
export function DepartmentFormScreen() {
  const { t } = useTranslation();
  const { control, branches, parents, branchLabel, parentLabel, ...screen } =
    useDepartmentFormScreen();
  return (
    <FormScreen {...screen}>
      <CodeAndNames control={control} />
      <FormRecordPicker
        control={control}
        name="branch_id"
        label={t('organizations.departments.branch')}
        helper={t('organizations.departments.branchHelper')}
        source={branches}
        valueLabel={branchLabel}
        clearable
      />
      <FormRecordPicker
        control={control}
        name="parent_id"
        label={t('organizations.departments.parent')}
        helper={t('organizations.departments.parentHelper')}
        source={parents}
        valueLabel={parentLabel}
        clearable
      />
    </FormScreen>
  );
}
