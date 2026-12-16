import DateTimePicker from '@react-native-community/datetimepicker';
import { useState } from 'react';
import { useTranslation } from 'react-i18next';
import { View } from 'react-native';

import { useLanguage } from '@/localization';
import { createStyles, useTheme } from '@/theme';

import { AppButton } from './AppButton';
import { BottomSheet } from './BottomSheet';

export interface DatePickerSheetProps {
  visible: boolean;
  onClose: () => void;
  /** Translated. */
  title: string;
  mode: 'date' | 'time';
  /** What is chosen, or null while nothing is. */
  value: Date | null;
  /** The day or time to start from while nothing is chosen. */
  suggested: () => Date;
  onPick: (date: Date) => void;
  /** Offers to take the choice out again. */
  onClear?: () => void;
  minimumDate?: Date;
  maximumDate?: Date;
}

/** The system's own calendar or clock in a sheet, as iOS has it (`DateField`). */
export function DatePickerSheet({ visible, onClose, title, ...picker }: DatePickerSheetProps) {
  return (
    <BottomSheet visible={visible} onClose={onClose} title={title}>
      <PickerBody {...picker} onClose={onClose} />
    </BottomSheet>
  );
}

function PickerBody({
  mode,
  value,
  suggested,
  onPick,
  onClear,
  onClose,
  minimumDate,
  maximumDate,
}: Omit<DatePickerSheetProps, 'visible' | 'title'>) {
  const { t } = useTranslation();
  const language = useLanguage();
  const styles = useStyles();
  const { colors, mode: scheme } = useTheme();
  const [start] = useState(() => within(suggested(), minimumDate, maximumDate));
  const done = () => {
    // The picker shows a day as if it were chosen, and tapping that one tells nothing.
    if (!value) onPick(start);
    onClose();
  };
  const clear = () => {
    onClear?.();
    onClose();
  };
  return (
    <View style={styles.body}>
      <DateTimePicker
        testID="date-field-picker"
        value={value ?? start}
        mode={mode}
        display={mode === 'time' ? 'spinner' : 'inline'}
        locale={language}
        themeVariant={scheme}
        accentColor={colors.primary}
        minimumDate={minimumDate}
        maximumDate={maximumDate}
        onValueChange={(_event, date) => onPick(date)}
        style={styles.picker}
      />
      <AppButton label={t('actions.done')} onPress={done} />
      {onClear && value && (
        <AppButton label={t('actions.clear')} onPress={clear} variant="tertiary" />
      )}
    </View>
  );
}

/** The date, or the nearest one that may be picked. */
function within(date: Date, earliest?: Date, latest?: Date): Date {
  if (earliest && date < earliest) return earliest;
  if (latest && date > latest) return latest;
  return date;
}

const useStyles = createStyles(({ spacing }) => ({
  body: { gap: spacing.md, paddingHorizontal: spacing.lg, paddingBottom: spacing.lg },
  // The system's month is narrower than the sheet.
  picker: { alignSelf: 'center' },
}));
