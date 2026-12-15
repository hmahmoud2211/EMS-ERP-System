import { useState } from 'react';
import { useTranslation } from 'react-i18next';
import { View } from 'react-native';

import type { RecordOption, RecordSource } from '@/api';
import { createStyles } from '@/theme';

import { AppButton } from './AppButton';
import { BottomSheet } from './BottomSheet';
import { ChoiceButton } from './ChoiceButton';
import { RecordPickerList } from './RecordPickerList';

export interface RecordsPickerProps<Item> {
  /** Translated; also the sheet's title. */
  label: string;
  /** The chosen records, with their names. */
  value: readonly RecordOption[];
  source: RecordSource<Item>;
  onChange: (value: RecordOption[]) => void;
  placeholder?: string;
  invalid?: boolean;
  disabled?: boolean;
  /** Read out as "Label, required". */
  required?: boolean;
}

/**
 * A field that picks several records from an API list, such as a meeting's people: a sheet with
 * search and paging, and what was chosen already at its top, to take out again.
 */
export function RecordsPicker<Item>({
  label,
  value,
  source,
  onChange,
  placeholder,
  invalid = false,
  disabled = false,
  required = false,
}: RecordsPickerProps<Item>) {
  const { t } = useTranslation();
  const styles = useStyles();
  // What was chosen when the sheet opened stays at its top, so no row moves under a finger.
  const [pinned, setPinned] = useState<readonly RecordOption[] | null>(null);
  const shown =
    value.length === 0
      ? (placeholder ?? t('forms.nothingChosen'))
      : value.length <= 2
        ? value.map((option) => option.label).join(t('app.listSeparator'))
        : t('forms.chosenCount', { count: value.length });
  const name = required ? t('forms.requiredLabel', { label }) : label;
  const close = () => setPinned(null);
  const toggle = (option: RecordOption | null) => {
    if (option === null) return;
    const without = value.filter(({ id }) => id !== option.id);
    onChange(without.length < value.length ? without : [...value, option]);
  };
  return (
    <>
      <ChoiceButton
        shown={shown}
        chosen={value.length > 0}
        accessibilityLabel={t('forms.selectLabel', { label: name, value: shown })}
        onPress={() => setPinned(value)}
        expanded={pinned !== null}
        invalid={invalid}
        disabled={disabled}
      />
      <BottomSheet visible={pinned !== null} onClose={close} title={label}>
        {pinned !== null && (
          <RecordPickerList
            source={source}
            chosen={value.map((option) => option.id)}
            pinned={pinned}
            onChoose={toggle}
          />
        )}
        <View style={styles.footer}>
          <AppButton label={t('actions.done')} onPress={close} />
        </View>
      </BottomSheet>
    </>
  );
}

const useStyles = createStyles(({ spacing }) => ({
  footer: { padding: spacing.lg },
}));
