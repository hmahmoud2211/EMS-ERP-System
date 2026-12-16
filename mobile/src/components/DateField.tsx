import { DateTimePickerAndroid } from '@react-native-community/datetimepicker';
import { useState } from 'react';
import { useTranslation } from 'react-i18next';
import { Platform } from 'react-native';

import { useFormatters } from '@/localization';
import { fromCalendarDate, toCalendarDate } from '@/utils/calendarDate';
import { fromClockTime, toClockTime } from '@/utils/clockTime';

import { ChoiceButton } from './ChoiceButton';
import { DatePickerSheet } from './DatePickerSheet';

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
 * dialog on Android and a sheet on iOS, in the interface language. Either starts from today or
 * now, and confirming it takes what it shows.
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
        <DatePickerSheet
          visible={open}
          onClose={() => setOpen(false)}
          title={label}
          mode={mode}
          value={value ? toPicker(value) : null}
          suggested={() => toPicker(null)}
          {...limits}
          onPick={pick}
          onClear={onClear}
        />
      )}
    </>
  );
}
