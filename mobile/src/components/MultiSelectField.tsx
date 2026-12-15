import { useState } from 'react';
import { useTranslation } from 'react-i18next';
import { FlatList, View } from 'react-native';

import { createStyles } from '@/theme';

import { AppButton } from './AppButton';
import { BottomSheet } from './BottomSheet';
import { ChoiceButton } from './ChoiceButton';
import { ListItem } from './ListItem';
import { ListSeparator } from './ListSeparator';
import type { SelectOption } from './SelectField';

export interface MultiSelectFieldProps<Value extends string> {
  /** Translated; also the sheet's title. */
  label: string;
  value: readonly Value[];
  options: readonly SelectOption<Value>[];
  onChange: (value: Value[]) => void;
  invalid?: boolean;
  disabled?: boolean;
  /** Read out as "Label, required". */
  required?: boolean;
}

/** A field that opens a sheet of options to tick, several at once, in the options' order. */
export function MultiSelectField<Value extends string>({
  label,
  value,
  options,
  onChange,
  invalid = false,
  disabled = false,
  required = false,
}: MultiSelectFieldProps<Value>) {
  const { t } = useTranslation();
  const styles = useStyles();
  const [open, setOpen] = useState(false);
  const chosen = options.filter((option) => value.includes(option.value));
  const shown =
    chosen.length === 0
      ? t('forms.nothingChosen')
      : chosen.length <= 2
        ? chosen.map((option) => option.label).join(', ')
        : t('forms.chosenCount', { count: chosen.length });
  const name = required ? t('forms.requiredLabel', { label }) : label;
  const toggle = (item: Value) => {
    const next = value.includes(item) ? value.filter((v) => v !== item) : [...value, item];
    onChange(options.map((option) => option.value).filter((v) => next.includes(v)));
  };
  return (
    <>
      <ChoiceButton
        shown={shown}
        chosen={chosen.length > 0}
        accessibilityLabel={t('forms.selectLabel', { label: name, value: shown })}
        onPress={() => setOpen(true)}
        expanded={open}
        invalid={invalid}
        disabled={disabled}
      />
      <BottomSheet visible={open} onClose={() => setOpen(false)} title={label}>
        <FlatList
          data={options}
          keyExtractor={(option) => option.value}
          ItemSeparatorComponent={ListSeparator}
          renderItem={({ item }) => (
            <ListItem
              title={item.label}
              subtitle={item.description}
              selected={value.includes(item.value)}
              onPress={() => toggle(item.value)}
            />
          )}
        />
        <View style={styles.footer}>
          <AppButton label={t('actions.done')} onPress={() => setOpen(false)} />
        </View>
      </BottomSheet>
    </>
  );
}

const useStyles = createStyles(({ spacing }) => ({
  footer: { padding: spacing.lg },
}));
