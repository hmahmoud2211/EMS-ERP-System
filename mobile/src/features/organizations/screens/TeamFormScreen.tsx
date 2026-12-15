import { useTranslation } from 'react-i18next';

import { CodeAndNames, FormRecordPicker, FormScreen } from '@/components';

import { useTeamFormScreen } from '../hooks/useTeamFormScreen';

/** A new team, or a team: the route says which (`…/teams/new` or `/admin/teams/[teamId]`). */
export function TeamFormScreen() {
  const { t } = useTranslation();
  const { control, departments, departmentLabel, ...screen } = useTeamFormScreen();
  return (
    <FormScreen {...screen}>
      <CodeAndNames control={control} />
      <FormRecordPicker
        control={control}
        name="department_id"
        label={t('organizations.teams.department')}
        source={departments}
        valueLabel={departmentLabel}
        required
      />
    </FormScreen>
  );
}
