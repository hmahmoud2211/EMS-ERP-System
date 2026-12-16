import { useTranslation } from 'react-i18next';

import { CodeAndNames, FormScreen, FormSwitch } from '@/components';

import { useEmploymentTypeFormScreen } from '../hooks/useEmploymentTypeScreens';

/** A new employment type, or one: the route says which (`/new` or `/[employmentTypeId]`). */
export function EmploymentTypeFormScreen() {
  const { t } = useTranslation();
  const { screen, control } = useEmploymentTypeFormScreen();
  return (
    <FormScreen {...screen}>
      <CodeAndNames control={control} />
      <FormSwitch
        control={control}
        name="requires_end_date"
        label={t('employees.types.needsEnd')}
        description={t('employees.types.needsEndHelper')}
      />
    </FormScreen>
  );
}
