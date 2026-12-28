import type { Control, FieldValues, Path } from 'react-hook-form';
import { useTranslation } from 'react-i18next';

import {
  FormDateField,
  FormRecordPicker,
  FormSection,
  FormSelect,
  FormTextField,
} from '@/components';
import { OwnerField } from '@/features/crm';

import type { useProjectChoices } from '../hooks/useProjectChoices';

export interface ProjectFieldsProps<Values extends FieldValues> {
  control: Control<Values>;
  choices: ReturnType<typeof useProjectChoices>;
  /** Translated: what happens without a manager, and without days. */
  managerHelper: string;
  daysHelper?: string;
}

/** What a new project and an existing one both say: its type, who runs it and where, its
 * priority, and the days it is planned for. */
export function ProjectFields<Values extends FieldValues>({
  control,
  choices,
  managerHelper,
  daysHelper,
}: ProjectFieldsProps<Values>) {
  const { t } = useTranslation();
  const field = (name: string) => ({ control, name: name as Path<Values> });
  return (
    <>
      <FormSection>
        <FormRecordPicker
          {...field('category_id')}
          {...choices.category}
          label={t('projects.fields.category')}
          required
        />
        <FormRecordPicker
          {...field('department_id')}
          {...choices.department}
          label={t('projects.fields.department')}
          required
        />
        <FormRecordPicker
          {...field('branch_id')}
          {...choices.branch}
          label={t('projects.fields.branch')}
          helper={t('projects.fields.branchHelper')}
        />
        <OwnerField
          {...field('manager_user_id')}
          label={t('projects.fields.manager')}
          helper={managerHelper}
          choice={choices.manager}
        />
        <FormSelect
          {...field('priority')}
          label={t('projects.fields.priority')}
          options={choices.priorities}
          required
        />
      </FormSection>
      <FormSection title={t('projects.plan')}>
        <FormDateField
          {...field('starts_on')}
          label={t('projects.fields.startsOn')}
          helper={daysHelper}
          clearable
        />
        <FormDateField {...field('due_on')} label={t('projects.fields.dueOn')} clearable />
        <FormTextField {...field('location')} label={t('projects.fields.location')} />
        <FormTextField
          {...field('description')}
          label={t('projects.fields.description')}
          multiline
        />
      </FormSection>
    </>
  );
}
