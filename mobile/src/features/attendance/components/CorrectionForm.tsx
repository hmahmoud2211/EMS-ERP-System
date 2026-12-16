import { useTranslation } from 'react-i18next';

import {
  AppButton,
  AppText,
  FormErrorMessage,
  FormScreen,
  FormSection,
  SectionHeader,
} from '@/components';

import { type CorrectionFormOptions, useCorrectionForm } from '../hooks/useCorrectionForm';
import { useStayList } from '../hooks/useStayList';
import { useWorkModeOptions } from '../hooks/useWorkModeOptions';
import { DayCard } from './DayCard';
import { RequestFields } from './RequestFields';
import { StayFields } from './StayFields';

/** What a day should have had, beside its plan and what it has now. */
export function CorrectionForm(options: CorrectionFormOptions) {
  const { t } = useTranslation();
  const { day, employee } = options;
  const { screen, control, setValue } = useCorrectionForm(options);
  const stays = useStayList(control, day);
  const modes = useWorkModeOptions();
  return (
    <FormScreen {...screen}>
      {employee && <SectionHeader title={employee} />}
      <DayCard day={day} today={options.today} title={options.date} />
      <FormSection title={t('attendance.corrections.should')}>
        {stays.rows.map((row) => (
          <StayFields
            key={row.key}
            control={control}
            setValue={setValue}
            row={row}
            modes={modes}
            title={
              stays.rows.length > 1
                ? t('attendance.stays.number', { number: row.index + 1 })
                : undefined
            }
          />
        ))}
        {stays.rows.length === 0 && (
          <AppText tone="secondary">{t('attendance.corrections.notThere')}</AppText>
        )}
        {stays.error && <FormErrorMessage message={stays.error} />}
        {stays.add && (
          <AppButton
            label={t('attendance.stays.add')}
            icon="plus"
            onPress={stays.add}
            variant="secondary"
          />
        )}
      </FormSection>
      <RequestFields control={control} types={options.types} />
    </FormScreen>
  );
}
