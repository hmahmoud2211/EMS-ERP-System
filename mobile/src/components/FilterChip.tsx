import { Pressable } from 'react-native';

import { createStyles, useTheme } from '@/theme';

import { AppText } from './AppText';

export interface FilterChipProps {
  /** Translated. */
  label: string;
  selected: boolean;
  onPress: () => void;
  /** Read out with what it narrows, such as "Status: Active". */
  accessibilityLabel: string;
}

/** One choice of a `FilterBar`: filled while it is chosen. */
export function FilterChip({ label, selected, onPress, accessibilityLabel }: FilterChipProps) {
  const styles = useStyles();
  const { spacing } = useTheme();
  return (
    <Pressable
      onPress={onPress}
      accessibilityRole="radio"
      accessibilityLabel={accessibilityLabel}
      accessibilityState={{ checked: selected }}
      // The chip is drawn lower than a touch target; the slop makes up for it.
      hitSlop={spacing.xs}
      style={({ pressed }) => [styles.chip, selected && styles.selected, pressed && styles.pressed]}
    >
      <AppText variant="label" tone={selected ? 'onPrimary' : 'secondary'}>
        {label}
      </AppText>
    </Pressable>
  );
}

const useStyles = createStyles(({ colors, spacing, radius, layout }) => ({
  chip: {
    minHeight: layout.minTouchTarget - spacing.sm,
    justifyContent: 'center',
    paddingHorizontal: spacing.lg,
    borderRadius: radius.pill,
    borderWidth: layout.borderWidth.thin,
    borderColor: colors.border,
    backgroundColor: colors.surfaceElevated,
  },
  selected: { backgroundColor: colors.primary, borderColor: colors.primary },
  pressed: { opacity: layout.opacity.pressed },
}));
