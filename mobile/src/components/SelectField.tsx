import { useState } from 'react';
import { useTranslation } from 'react-i18next';
import { FlatList } from 'react-native';

import type { AppIconName } from './AppIcon';
import { BottomSheet } from './BottomSheet';
import { ChoiceButton } from './ChoiceButton';
import { ListItem } from './ListItem';
import { ListSeparator } from './ListSeparator';

export interface SelectOption<Value extends string = string> {
  value: Value;
  /** Translated. */
  label: string;
  description?: string;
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
   * shows the label and the choice, for a `ListGroup`.
   */
  variant?: 'field' | 'row';
  /** The row's leading icon. */
  icon?: AppIconName;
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
}: SelectFieldProps<Value>) {
  const { t } = useTranslation();
  const [open, setOpen] = useState(false);
  const chosen = options.find((option) => option.value === value);
  const shown = chosen?.label ?? placeholder ?? t('forms.nothingChosen');
  const name = required ? t('forms.requiredLabel', { label }) : label;
  const accessibilityLabel = t('forms.selectLabel', { label: name, value: shown });
  return (
    <>
      {variant === 'row' ? (
        <ListItem
          title={label}
          value={shown}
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
      <BottomSheet visible={open} onClose={() => setOpen(false)} title={label}>
        <FlatList
          data={options}
          keyExtractor={(option) => option.value}
          ItemSeparatorComponent={ListSeparator}
          renderItem={({ item }) => (
            <ListItem
              title={item.label}
              subtitle={item.description}
              selected={item.value === value}
              onPress={() => {
                setOpen(false);
                onChange(item.value);
              }}
            />
          )}
        />
      </BottomSheet>
    </>
  );
}
