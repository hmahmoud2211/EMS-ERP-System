import { useTranslation } from 'react-i18next';
import { Pressable, ScrollView } from 'react-native';

import { createStyles } from '@/theme';

import { AppText } from './AppText';
import type { SelectOption } from './SelectField';

export interface FilterBarProps<Value extends string> {
  /** Translated: what the chips narrow, such as "Status"; read out with each chip. */
  label: string;
  options: readonly SelectOption<Value>[];
  /** The chosen option, or null for all of them. */
  value: Value | null;
  onChange: (value: Value | null) => void;
}

/**
 * A row of chips that narrows a list to one option, "All" first (DESIGN_SYSTEM §9). The choice
 * belongs in the list's query, so the API filters.
 */
export function FilterBar<Value extends string>({
  label,
  options,
  value,
  onChange,
}: FilterBarProps<Value>) {
  const { t } = useTranslation();
  const styles = useStyles();
  const chips: { value: Value | null; label: string }[] = [
    { value: null, label: t('forms.all') },
    ...options,
  ];
  return (
    <ScrollView
      horizontal
      showsHorizontalScrollIndicator={false}
      keyboardShouldPersistTaps="handled"
      contentContainerStyle={styles.row}
      accessibilityRole="radiogroup"
    >
      {chips.map((chip) => {
        const selected = chip.value === value;
        return (
          <Pressable
            key={chip.value ?? 'all'}
            onPress={() => onChange(chip.value)}
            accessibilityRole="radio"
            accessibilityLabel={t('forms.selectLabel', { label, value: chip.label })}
            accessibilityState={{ checked: selected }}
            style={[styles.chip, selected && styles.selected]}
          >
            <AppText variant="label" tone={selected ? 'onPrimary' : 'secondary'}>
              {chip.label}
            </AppText>
          </Pressable>
        );
      })}
    </ScrollView>
  );
}

const useStyles = createStyles(({ colors, spacing, radius, layout }) => ({
  row: { gap: spacing.sm },
  chip: {
    minHeight: layout.minTouchTarget,
    justifyContent: 'center',
    paddingHorizontal: spacing.lg,
    borderRadius: radius.pill,
    borderWidth: layout.borderWidth.thin,
    borderColor: colors.borderStrong,
    backgroundColor: colors.surface,
  },
  selected: { backgroundColor: colors.primary, borderColor: colors.primary },
}));
