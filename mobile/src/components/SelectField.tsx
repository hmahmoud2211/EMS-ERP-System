import { useState } from 'react';
import { useTranslation } from 'react-i18next';
import { FlatList, View } from 'react-native';

import { createStyles } from '@/theme';

import type { AppIconName } from './AppIcon';
import { BottomSheet } from './BottomSheet';
import { ChoiceButton } from './ChoiceButton';
import { ListItem } from './ListItem';
import { ListSeparator } from './ListSeparator';
import { SearchBar } from './SearchBar';

export interface SelectOption<Value extends string = string> {
  value: Value;
  /** Translated. */
  label: string;
  description?: string;
  icon?: AppIconName;
}

export interface SelectFieldProps<Value extends string> {
  label: string;
  value: Value | null;
  options: readonly SelectOption<Value>[];
  onChange: (value: Value) => void;
  /** Shown while nothing is chosen. */
  placeholder?: string;
  invalid?: boolean;
  disabled?: boolean;
  /** Read out as "Label, required". */
  required?: boolean;
  /**
   * `field`: the bare control, labelled by its form (`FormSelect`). `row`: a settings row that
   * shows the label and the choice, for a `ListGroup`. `stackedRow`: the same, with the choice
   * under the label, for long names.
   */
  variant?: 'field' | 'row' | 'stackedRow';
  /** The row's leading icon. */
  icon?: AppIconName;
  /** A search field over the options, which filters them on the device. */
  searchable?: boolean;
}

/** A field that opens a sheet of options; for preferences and short lists of choices. */
export function SelectField<Value extends string>({
  label,
  value,
  options,
  onChange,
  placeholder,
  invalid = false,
  disabled = false,
  required = false,
  variant = 'field',
  icon,
  searchable = false,
}: SelectFieldProps<Value>) {
  const { t } = useTranslation();
  const styles = useStyles();
  const [open, setOpen] = useState(false);
  const [term, setTerm] = useState('');
  const close = () => {
    setOpen(false);
    setTerm('');
  };
  const wanted = term.trim().toLocaleLowerCase();
  const listed = wanted
    ? options.filter((option) => option.label.toLocaleLowerCase().includes(wanted))
    : options;
  const chosen = options.find((option) => option.value === value);
  const shown = chosen?.label ?? placeholder ?? t('forms.nothingChosen');
  const name = required ? t('forms.requiredLabel', { label }) : label;
  const accessibilityLabel = t('forms.selectLabel', { label: name, value: shown });
  return (
    <>
      {variant !== 'field' ? (
        <ListItem
          title={label}
          {...(variant === 'row' ? { value: shown } : { subtitle: shown })}
          icon={icon}
          onPress={disabled ? undefined : () => setOpen(true)}
          accessibilityLabel={accessibilityLabel}
        />
      ) : (
        <ChoiceButton
          shown={shown}
          chosen={chosen !== undefined}
          accessibilityLabel={accessibilityLabel}
          onPress={() => setOpen(true)}
          expanded={open}
          invalid={invalid}
          disabled={disabled}
        />
      )}
      <BottomSheet visible={open} onClose={close} title={label}>
        {searchable && (
          <View style={styles.search}>
            <SearchBar value={term} onChangeText={setTerm} placeholder={t('forms.search')} />
          </View>
        )}
        <FlatList
          data={listed}
          keyboardShouldPersistTaps="handled"
          keyExtractor={(option) => option.value}
          ItemSeparatorComponent={ListSeparator}
          renderItem={({ item }) => (
            <ListItem
              title={item.label}
              subtitle={item.description}
              icon={item.icon}
              selected={item.value === value}
              onPress={() => {
                close();
                onChange(item.value);
              }}
            />
          )}
        />
      </BottomSheet>
    </>
  );
}

const useStyles = createStyles(({ spacing }) => ({
  search: { paddingHorizontal: spacing.lg, paddingBottom: spacing.sm },
}));
