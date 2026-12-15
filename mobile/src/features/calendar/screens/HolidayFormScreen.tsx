import { useTranslation } from 'react-i18next';

import { ActionList, CodeAndNames, FormDateField, FormScreen, FormSwitch } from '@/components';

import { useHolidayFormScreen } from '../hooks/useHolidayFormScreen';

/** A holiday of a work calendar: the route says which, or a new one. */
export function HolidayFormScreen() {
  const { t } = useTranslation();
  const { screen, control, actions } = useHolidayFormScreen();
  return (
    <FormScreen {...screen}>
      <CodeAndNames control={control} code={null} />
      <FormDateField
        control={control}
        name="starts_on"
        label={t('calendar.holidays.startsOn')}
        required
      />
      <FormDateField
        control={control}
        name="ends_on"
        label={t('calendar.holidays.endsOn')}
        helper={t('calendar.holidays.endsHelper')}
        clearable
      />
      <FormSwitch
        control={control}
        name="is_half_day"
        label={t('calendar.holidays.half')}
        description={t('calendar.holidays.halfHelper')}
      />
      <ActionList title={t('actions.title')} items={actions} />
    </FormScreen>
  );
}
