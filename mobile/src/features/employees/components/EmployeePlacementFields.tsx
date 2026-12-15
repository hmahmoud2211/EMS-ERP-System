import type { Control } from 'react-hook-form';
import { useTranslation } from 'react-i18next';

import { FormRecordPicker, FormSection, FormSwitch } from '@/components';

import type { useEmployeeFormScreen } from '../hooks/useEmployeeFormScreen';
import type { EmployeeValues } from '../schemas/employeeFormSchema';

export interface EmployeePlacementFieldsProps {
  control: Control<EmployeeValues>;
  /** The pickers' sources; `accounts` is null without `users.view`. */
  sources: ReturnType<typeof useEmployeeFormScreen>['sources'];
  /** The edited record's choices by name, until the pickers load. */
  labels: Record<
    'branch' | 'department' | 'team' | 'position' | 'manager' | 'account',
    string | null
  >;
}

/** Where the employee works (D-036): placement, manager, the head and lead flags, the account. */
export function EmployeePlacementFields({
  control,
  sources,
  labels,
}: EmployeePlacementFieldsProps) {
  const { t } = useTranslation();
  return (
    <FormSection title={t('employees.sections.placement')}>
      <FormRecordPicker
        control={control}
        name="branch_id"
        label={t('employees.fields.branch')}
        source={sources.branches}
        valueLabel={labels.branch}
        required
      />
      <FormRecordPicker
        control={control}
        name="department_id"
        label={t('employees.fields.department')}
        source={sources.departments}
        valueLabel={labels.department}
        required
      />
      <FormRecordPicker
        control={control}
        name="team_id"
        label={t('employees.fields.team')}
        helper={t('employees.fields.teamHelper')}
        source={sources.teams}
        valueLabel={labels.team}
        clearable
      />
      <FormRecordPicker
        control={control}
        name="job_position_id"
        label={t('employees.fields.position')}
        source={sources.positions}
        valueLabel={labels.position}
        clearable
      />
      <FormRecordPicker
        control={control}
        name="manager_employee_id"
        label={t('employees.fields.manager')}
        source={sources.managers}
        valueLabel={labels.manager}
        clearable
      />
      <FormSwitch control={control} name="is_department_head" label={t('employees.fields.head')} />
      <FormSwitch control={control} name="is_team_lead" label={t('employees.fields.lead')} />
      {sources.accounts && (
        <FormRecordPicker
          control={control}
          name="user_id"
          label={t('employees.fields.account')}
          helper={t('employees.fields.accountHelper')}
          source={sources.accounts}
          valueLabel={labels.account}
          clearable
        />
      )}
    </FormSection>
  );
}
