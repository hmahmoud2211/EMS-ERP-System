import { useState } from 'react';
import { useTranslation } from 'react-i18next';
import { FlatList, Pressable } from 'react-native';

import { createStyles } from '@/theme';

import { AppIcon, type AppIconName } from './AppIcon';
import { AppText } from './AppText';
import { ListSeparator } from './ListSeparator';
import { BottomSheet } from './BottomSheet';
import { ListItem } from './ListItem';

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
  const styles = useStyles();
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
        <Pressable
          onPress={() => setOpen(true)}
          disabled={disabled}
          accessibilityRole="button"
          accessibilityLabel={accessibilityLabel}
          accessibilityState={{ disabled, expanded: open }}
          style={[styles.field, invalid && styles.invalid, disabled && styles.disabled]}
        >
          <AppText tone={chosen ? 'primary' : 'secondary'} style={styles.value}>
            {shown}
          </AppText>
          <AppIcon name="chevron-down" />
        </Pressable>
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

const useStyles = createStyles(({ colors, status, spacing, radius, layout }) => ({
  field: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: spacing.sm,
    minHeight: layout.minTouchTarget,
    paddingHorizontal: spacing.md,
    borderWidth: layout.borderWidth.thin,
    borderColor: colors.borderStrong,
    borderRadius: radius.md,
    backgroundColor: colors.surface,
  },
  invalid: { borderColor: status.danger.fg, borderWidth: layout.borderWidth.focus },
  disabled: { backgroundColor: colors.surfaceMuted, opacity: layout.opacity.disabled },
  value: { flex: 1 },
}));
