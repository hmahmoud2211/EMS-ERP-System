import { type ComponentRef, useRef } from 'react';
import { useTranslation } from 'react-i18next';
import { ScrollView } from 'react-native';

import { useScreenInsets } from '@/hooks/useScreenFrame';
import { createStyles, useTheme } from '@/theme';

import { FilterChip } from './FilterChip';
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
 * A row of chips that narrows a list to one option, "All" first (DESIGN_SYSTEM §9), scrolling
 * through the gutter to the screen's edge. The choice belongs in the list's query, so the API
 * filters.
 */
export function FilterBar<Value extends string>({
  label,
  options,
  value,
  onChange,
}: FilterBarProps<Value>) {
  const { t } = useTranslation();
  const styles = useStyles();
  const { direction } = useTheme();
  const { side } = useScreenInsets();
  const bleed = { marginHorizontal: -side };
  const gutter = { paddingHorizontal: side };
  const bar = useRef<ComponentRef<typeof ScrollView>>(null);
  // Right to left, iOS opens a scroll view it reuses at its far end (React Native 0.88). What
  // `scrollToEnd` calls the end is where the row starts.
  const toStart = () => bar.current?.scrollToEnd({ animated: false });
  const chips: { value: Value | null; label: string }[] = [
    { value: null, label: t('forms.all') },
    ...options,
  ];
  return (
    <ScrollView
      ref={bar}
      horizontal
      onContentSizeChange={direction === 'rtl' ? toStart : undefined}
      showsHorizontalScrollIndicator={false}
      keyboardShouldPersistTaps="handled"
      style={[styles.bar, bleed]}
      contentContainerStyle={[styles.row, gutter]}
      accessibilityRole="radiogroup"
    >
      {chips.map((chip) => (
        <FilterChip
          key={chip.value ?? 'all'}
          label={chip.label}
          selected={chip.value === value}
          onPress={() => onChange(chip.value)}
          accessibilityLabel={t('forms.selectLabel', { label, value: chip.label })}
        />
      ))}
    </ScrollView>
  );
}

const useStyles = createStyles(({ spacing }) => ({
  // Beside a list that fills the screen, a scroll view would otherwise take a share of the height.
  bar: { flexGrow: 0, flexShrink: 0 },
  row: { gap: spacing.sm, paddingVertical: spacing.xs },
}));
