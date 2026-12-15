import { Pressable } from 'react-native';

import { createStyles } from '@/theme';

import { AppIcon } from './AppIcon';
import { AppText } from './AppText';

export interface ChoiceButtonProps {
  /** What the field shows: the choice, or a placeholder. */
  shown: string;
  /** Whether something is chosen; a placeholder is shown in the secondary tone. */
  chosen: boolean;
  /** Translated, such as "Department, required: Sales". */
  accessibilityLabel: string;
  onPress: () => void;
  /** Whether its sheet is open. */
  expanded: boolean;
  invalid?: boolean;
  disabled?: boolean;
}

/** The closed field of a picker (`SelectField`, `RecordPicker`): the choice and a chevron. */
export function ChoiceButton({
  shown,
  chosen,
  accessibilityLabel,
  onPress,
  expanded,
  invalid = false,
  disabled = false,
}: ChoiceButtonProps) {
  const styles = useStyles();
  return (
    <Pressable
      onPress={onPress}
      disabled={disabled}
      accessibilityRole="button"
      accessibilityLabel={accessibilityLabel}
      accessibilityState={{ disabled, expanded }}
      style={[styles.field, invalid && styles.invalid, disabled && styles.disabled]}
    >
      <AppText tone={chosen ? 'primary' : 'secondary'} style={styles.value}>
        {shown}
      </AppText>
      <AppIcon name="chevron-down" />
    </Pressable>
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
