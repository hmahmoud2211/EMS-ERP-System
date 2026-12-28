import { useTranslation } from 'react-i18next';

import {
  AppText,
  FormDateField,
  FormMultiSelect,
  FormRecordsPicker,
  FormScreen,
  FormSection,
  FormSelect,
  FormTextField,
} from '@/components';

import { useTaskFormScreen } from '../hooks/useTaskFormScreen';

/** A task of a project, or a subtask: what it is, who does it, when, and what it waits for. */
export function TaskFormScreen() {
  const { t } = useTranslation();
  const { screen, control, about, parts, priorities, members, others } = useTaskFormScreen();
  return (
    <FormScreen {...screen}>
      <AppText tone="secondary">{about}</AppText>
      <FormSection>
        <FormTextField
          control={control}
          name="title"
          label={t('projects.tasks.fields.title')}
          required
        />
        <FormMultiSelect
          control={control}
          name="assignee_ids"
          label={t('projects.tasks.fields.assignees')}
          helper={t('projects.tasks.fields.assigneesHelper')}
          options={members}
        />
        {parts && (
          <FormSelect
            control={control}
            name="element_id"
            label={t('projects.tasks.fields.part')}
            options={parts}
            searchable
          />
        )}
        <FormSelect
          control={control}
          name="priority"
          label={t('projects.fields.priority')}
          options={priorities}
          required
        />
      </FormSection>
      <FormSection title={t('projects.tasks.when')}>
        <FormDateField
          control={control}
          name="starts_on"
          label={t('projects.fields.startsOn')}
          clearable
        />
        <FormDateField
          control={control}
          name="due_on"
          label={t('projects.fields.dueOn')}
          clearable
        />
        <FormTextField
          control={control}
          name="planned_hours"
          label={t('projects.tasks.fields.plannedHours')}
          keyboardType="decimal-pad"
          ltr
        />
        <FormRecordsPicker
          control={control}
          name="depends_on_ids"
          label={t('projects.tasks.dependsOn')}
          helper={t('projects.tasks.fields.dependsOnHelper')}
          source={others}
        />
      </FormSection>
      <FormTextField
        control={control}
        name="description"
        label={t('projects.fields.description')}
        multiline
      />
    </FormScreen>
  );
}
