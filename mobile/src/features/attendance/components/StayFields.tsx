import type { Control, UseFormSetValue } from 'react-hook-form';
import { useTranslation } from 'react-i18next';
import { View } from 'react-native';

import {
  AppButton,
  AppCard,
  FormDateField,
  FormRecordPicker,
  FormSelect,
  type SelectOption,
} from '@/components';
import { createStyles } from '@/theme';

import { useLocationChoice } from '../hooks/useLocationChoice';
import type { useStayList } from '../hooks/useStayList';
import type { CorrectionValues } from '../schemas/requestSchemas';

export interface StayFieldsProps {
  control: Control<CorrectionValues>;
  setValue: UseFormSetValue<CorrectionValues>;
  row: ReturnType<typeof useStayList>['rows'][number];
  modes: readonly SelectOption[];
  /** Translated, when the day has several. */
  title?: string;
}

const TIMES = [
  { field: 'check_in', label: 'attendance.fields.checkIn' },
  { field: 'check_out', label: 'attendance.fields.checkOut' },
] as const;

/** One check-in with its check-out as it should have been: when, and where they worked. */
export function StayFields({ control, setValue, row, modes, title }: StayFieldsProps) {
  const { t } = useTranslation();
  const styles = useStyles();
  const { index, dates, placeName } = row;
  const places = useLocationChoice();
  const setPlace = (id: string | null, name: string) => {
    setValue(`stays.${index}.business_location_id`, id, { shouldDirty: true });
    setValue(`stays.${index}.business_location_name`, name, { shouldDirty: true });
  };
  return (
    <AppCard title={title}>
      <View style={styles.row}>
        {TIMES.map(({ field, label }) => (
          <View key={field} style={styles.half}>
            <FormDateField
              control={control}
              name={`stays.${index}.${field}`}
              label={t(label)}
              helper={dates[field]}
              mode="time"
              required
            />
          </View>
        ))}
      </View>
      <FormSelect
        control={control}
        name={`stays.${index}.work_mode`}
        label={t('attendance.fields.where')}
        options={modes}
        // Where they were belongs to how they worked.
        onChosen={() => setPlace(null, '')}
        required
      />
      {places && !row.remote && (
        <FormRecordPicker
          control={control}
          name={`stays.${index}.business_location_id`}
          label={t('attendance.fields.place')}
          source={places}
          valueLabel={placeName}
          onChosen={(option) => setPlace(option?.id ?? null, option?.label ?? '')}
          clearable
        />
      )}
      <AppButton label={t('attendance.stays.remove')} onPress={row.remove} variant="tertiary" />
    </AppCard>
  );
}

const useStyles = createStyles(({ spacing }) => ({
  row: { flexDirection: 'row', gap: spacing.sm },
  half: { flex: 1 },
}));
