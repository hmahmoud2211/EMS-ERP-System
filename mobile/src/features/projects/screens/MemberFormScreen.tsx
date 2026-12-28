import { useTranslation } from 'react-i18next';

import { AppText, FormRecordPicker, FormScreen, FormTextField } from '@/components';

import { useMemberFormScreen } from '../hooks/useMemberFormScreen';

/** Adds somebody to a project, or says what they do in it: the route says which (`/new` or
 * `/[memberId]`). */
export function MemberFormScreen() {
  const { t } = useTranslation();
  const { screen, control, person, employees } = useMemberFormScreen();
  return (
    <FormScreen {...screen}>
      {person === null ? (
        <FormRecordPicker
          control={control}
          name="employee_id"
          label={t('projects.members.employee')}
          source={employees}
          required
        />
      ) : (
        <AppText variant="subtitle">{person}</AppText>
      )}
      <FormTextField
        control={control}
        name="role"
        label={t('projects.members.role')}
        helper={t('projects.members.roleHelper')}
      />
    </FormScreen>
  );
}
