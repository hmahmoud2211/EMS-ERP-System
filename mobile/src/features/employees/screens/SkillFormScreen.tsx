import { useTranslation } from 'react-i18next';

import { CodeAndNames, FormRadioGroup, FormScreen } from '@/components';

import { useProfileChoices } from '../hooks/useProfileChoices';
import { useSkillFormScreen } from '../hooks/useSkillScreens';

/** A new skill or specialization, or one: the route says which (`/new` or `/[skillId]`). */
export function SkillFormScreen() {
  const { t } = useTranslation();
  const { skillKinds } = useProfileChoices();
  const { screen, control } = useSkillFormScreen();
  return (
    <FormScreen {...screen}>
      <CodeAndNames control={control} />
      <FormRadioGroup
        control={control}
        name="kind"
        label={t('employees.skillList.kind')}
        options={skillKinds}
      />
    </FormScreen>
  );
}
