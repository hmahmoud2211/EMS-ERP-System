import { useTranslation } from 'react-i18next';

import { FormRecordPicker, FormScreen, FormSelect } from '@/components';

import { useProfileChoices } from '../hooks/useProfileChoices';
import { useEmployeeSkillFormScreen } from '../hooks/useWorkFormScreens';

/** An employee's new skill, or the level of one they have: the route says which. */
export function EmployeeSkillFormScreen() {
  const { t } = useTranslation();
  const { skillLevels } = useProfileChoices();
  const { screen, control, editing, skills, skillLabel } = useEmployeeSkillFormScreen();
  return (
    <FormScreen {...screen}>
      <FormRecordPicker
        control={control}
        name="skill_id"
        label={t('employees.skills.skill')}
        source={skills}
        valueLabel={skillLabel}
        disabled={editing}
        required
      />
      <FormSelect
        control={control}
        name="level"
        label={t('employees.skills.level')}
        options={skillLevels}
      />
    </FormScreen>
  );
}
