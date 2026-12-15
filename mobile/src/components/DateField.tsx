import DateTimePicker, { DateTimePickerAndroid } from '@react-native-community/datetimepicker';
import { useState } from 'react';
import { useTranslation } from 'react-i18next';
import { Platform, View } from 'react-native';

import { useFormatters, useLanguage } from '@/localization';
import { createStyles, useTheme } from '@/theme';
import { fromCalendarDate, toCalendarDate } from '@/utils/calendarDate';

import { AppButton } from './AppButton';
import { BottomSheet } from './BottomSheet';
import { ChoiceButton } from './ChoiceButton';

export interface DateFieldProps {
  /** Translated; also the sheet's title. */
  label: string;
  /** A calendar date (`YYYY-MM-DD`), or null while none is chosen. */
  value: string | null;
  onChange: (value: string) => void;
  /** The earliest and latest days that may be picked, as calendar dates. */
  minimumDate?: string;
  maximumDate?: string;
  invalid?: boolean;
  disabled?: boolean;
  /** Read out as "Label, required". */
  required?: boolean;
}

/**
 * A field for one day, such as a joining date: the system's own date picker, a dialog on
 * Android and a calendar in a sheet on iOS, in the interface language.
 */
export function DateField({
  label,
  value,
  onChange,
  minimumDate,
  maximumDate,
  invalid = false,
  disabled = false,
  required = false,
}: DateFieldProps) {
  const { t } = useTranslation();
  const format = useFormatters();
  const language = useLanguage();
  const styles = useStyles();
  const { colors, mode } = useTheme();
  const [open, setOpen] = useState(false);
  const shown = value ? format.calendarDate(value) : t('forms.nothingChosen');
  const name = required ? t('forms.requiredLabel', { label }) : label;
  const limits = {
    minimumDate: minimumDate ? fromCalendarDate(minimumDate) : undefined,
    maximumDate: maximumDate ? fromCalendarDate(maximumDate) : undefined,
  };
  const pick = (date: Date | undefined) => {
    if (date) onChange(toCalendarDate(date));
  };
  const press = () => {
    if (Platform.OS !== 'android') return setOpen(true);
    DateTimePickerAndroid.open({
      value: fromCalendarDate(value),
      mode: 'date',
      ...limits,
      onChange: (event, date) => {
        if (event.type === 'set') pick(date);
      },
    });
  };
  return (
    <>
      <ChoiceButton
        shown={shown}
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
              value={fromCalendarDate(value)}
              mode="date"
              display="inline"
              locale={language}
              themeVariant={mode}
              accentColor={colors.primary}
              {...limits}
              onChange={(_event, date) => pick(date)}
            />
            <AppButton label={t('actions.done')} onPress={() => setOpen(false)} />
          </View>
        </BottomSheet>
      )}
    </>
  );
}

const useStyles = createStyles(({ spacing }) => ({
  body: { gap: spacing.md, paddingHorizontal: spacing.lg, paddingBottom: spacing.lg },
}));
