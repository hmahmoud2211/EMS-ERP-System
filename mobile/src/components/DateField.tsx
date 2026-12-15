import DateTimePicker, { DateTimePickerAndroid } from '@react-native-community/datetimepicker';
import { useState } from 'react';
import { useTranslation } from 'react-i18next';
import { Platform, View } from 'react-native';

import { useFormatters, useLanguage } from '@/localization';
import { createStyles, useTheme } from '@/theme';
import { fromCalendarDate, toCalendarDate } from '@/utils/calendarDate';
import { fromClockTime, toClockTime } from '@/utils/clockTime';

import { AppButton } from './AppButton';
import { BottomSheet } from './BottomSheet';
import { ChoiceButton } from './ChoiceButton';

export interface DateFieldProps {
  /** Translated; also the sheet's title. */
  label: string;
  /** `time` picks a clock time instead of a day. */
  mode?: 'date' | 'time';
  /** A calendar date (`YYYY-MM-DD`) or a clock time (`HH:MM`), or null while none is chosen. */
  value: string | null;
  onChange: (value: string) => void;
  /** For a date that may stay empty: offers to take it out again. */
  onClear?: () => void;
  /** The earliest and latest days that may be picked, as calendar dates (`date` mode). */
  minimumDate?: string;
  maximumDate?: string;
  invalid?: boolean;
  disabled?: boolean;
  /** Read out as "Label, required". */
  required?: boolean;
  /** Shown while none is chosen, such as "From"; "Not chosen" otherwise. */
  placeholder?: string;
}

/**
 * A field for one day, such as a joining date, or a time of day: the system's own picker, a
 * dialog on Android and a sheet on iOS, in the interface language.
 */
export function DateField({
  label,
  mode = 'date',
  value,
  onChange,
  onClear,
  minimumDate,
  maximumDate,
  invalid = false,
  disabled = false,
  required = false,
  placeholder,
}: DateFieldProps) {
  const { t } = useTranslation();
  const format = useFormatters();
  const language = useLanguage();
  const styles = useStyles();
  const { colors, mode: scheme } = useTheme();
  const [open, setOpen] = useState(false);
  const time = mode === 'time';
  const [toPicker, fromPicker] = time
    ? [fromClockTime, toClockTime]
    : [fromCalendarDate, toCalendarDate];
  const shown = !value
    ? t('forms.nothingChosen')
    : time
      ? format.clockTime(value)
      : format.calendarDate(value);
  const name = required ? t('forms.requiredLabel', { label }) : label;
  const limits = {
    minimumDate: minimumDate && !time ? fromCalendarDate(minimumDate) : undefined,
    maximumDate: maximumDate && !time ? fromCalendarDate(maximumDate) : undefined,
  };
  const pick = (date: Date) => onChange(fromPicker(date));
  const clearing = onClear !== undefined && value !== null;
  const clear = () => {
    onClear?.();
    setOpen(false);
  };
  const press = () => {
    if (Platform.OS !== 'android') return setOpen(true);
    DateTimePickerAndroid.open({
      value: toPicker(value),
      mode,
      ...limits,
      neutralButton: clearing ? { label: t('actions.clear') } : undefined,
      onValueChange: (_event, date) => pick(date),
      onNeutralButtonPress: onClear,
    });
  };
  return (
    <>
      <ChoiceButton
        shown={value ? shown : (placeholder ?? shown)}
        chosen={value !== null}
        accessibilityLabel={t('forms.selectLabel', { label: name, value: shown })}
        onPress={press}
        expanded={open}
        invalid={invalid}
        disabled={disabled}
      />
      {Platform.OS !== 'android' && (
        <BottomSheet visible={open} onClose={() => setOpen(false)} title={label}>
          <View style={styles.body}>
            <DateTimePicker
              testID="date-field-picker"
              value={toPicker(value)}
              mode={mode}
              display={time ? 'spinner' : 'inline'}
              locale={language}
              themeVariant={scheme}
              accentColor={colors.primary}
              {...limits}
              onValueChange={(_event, date) => pick(date)}
              style={styles.picker}
            />
            <AppButton label={t('actions.done')} onPress={() => setOpen(false)} />
            {clearing && (
              <AppButton label={t('actions.clear')} onPress={clear} variant="tertiary" />
            )}
          </View>
        </BottomSheet>
      )}
    </>
  );
}

const useStyles = createStyles(({ spacing }) => ({
  body: { gap: spacing.md, paddingHorizontal: spacing.lg, paddingBottom: spacing.lg },
  // The system's month is narrower than the sheet.
  picker: { alignSelf: 'center' },
}));
