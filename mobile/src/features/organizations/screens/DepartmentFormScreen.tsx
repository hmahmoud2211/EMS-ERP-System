import { useTranslation } from 'react-i18next';

import { CodeAndNames, FormRecordPicker, FormScreen } from '@/components';

import { useDepartmentFormScreen } from '../hooks/useDepartmentFormScreen';

/** A new department, or a department: the route says which (`/new` or `/[departmentId]/edit`). */
export function DepartmentFormScreen() {
  const { t } = useTranslation();
  const {
    control,
    branches,
    parents,
    costCenters,
    costCenterLabel,
    branchLabel,
    parentLabel,
    ...screen
  } = useDepartmentFormScreen();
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
      <FormRecordPicker
        control={control}
        name="cost_center_id"
        label={t('organizations.departments.costCenter')}
        helper={t('organizations.departments.costCenterHelper')}
        source={costCenters}
        valueLabel={costCenterLabel}
        clearable
      />
    </FormScreen>
  );
}
