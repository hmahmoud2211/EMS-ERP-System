import { useTranslation } from 'react-i18next';

import { AppText, FormDateField, FormDuration, FormScreen } from '@/components';

import { RequestFields } from '../components/RequestFields';
import { useOvertimeFormScreen } from '../hooks/useOvertimeFormScreen';

/** Asking for overtime: which day, how long, and why. */
export function OvertimeFormScreen() {
  const { t } = useTranslation();
  const { screen, control, editing, latest, extra, types } = useOvertimeFormScreen();
  return (
    <FormScreen {...screen}>
      <AppText tone="secondary">{t('attendance.overtime.explained')}</AppText>
      <FormDateField
        control={control}
        name="work_date"
        label={t('attendance.fields.day')}
        maximumDate={latest}
        disabled={editing}
        required
      />
      {extra && <AppText>{extra}</AppText>}
      <FormDuration control={control} />
      <RequestFields control={control} types={types} />
    </FormScreen>
  );
}
