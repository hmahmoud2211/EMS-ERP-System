import { Pressable, View } from 'react-native';

import { createStyles, useTheme } from '@/theme';

import { AppIcon } from './AppIcon';
import { AppText } from './AppText';

export interface ChoiceRowProps {
  /** Translated. */
  label: string;
  /** A line under the label. */
  description?: string;
  /** A box ticked on its own (`checkbox`), or one choice of a group (`radio`). */
  kind: 'checkbox' | 'radio';
  selected: boolean;
  onPress: () => void;
  /** Read out instead of the label, such as "Label, required". */
  accessibilityLabel?: string;
  invalid?: boolean;
  disabled?: boolean;
}

/** A checkbox or radio row (`FormCheckbox`, `FormRadioGroup`): the mark, then the label. */
export function ChoiceRow({
  label,
  description,
  kind,
  selected,
  onPress,
  accessibilityLabel,
  invalid = false,
  disabled = false,
}: ChoiceRowProps) {
  const styles = useStyles();
  const { colors, status } = useTheme();
  const icons = {
    checkbox: ['checkbox-marked', 'checkbox-blank-outline'],
    radio: ['radiobox-marked', 'radiobox-blank'],
  } as const;
  const [on, off] = icons[kind];
  const color = selected ? colors.primary : invalid ? status.danger.fg : undefined;
  return (
    <Pressable
      onPress={onPress}
      disabled={disabled}
      accessibilityRole={kind}
      accessibilityLabel={accessibilityLabel ?? label}
      accessibilityHint={description}
      accessibilityState={{ checked: selected, disabled }}
      style={[styles.row, disabled && styles.disabled]}
    >
      <AppIcon name={selected ? on : off} size="lg" color={color} />
      {/* The row reads out its label itself, so the text isn't heard twice. */}
      <View
        style={styles.text}
        accessibilityElementsHidden
        importantForAccessibility="no-hide-descendants"
      >
        <AppText>{label}</AppText>
        {description && (
          <AppText variant="caption" tone="secondary">
            {description}
          </AppText>
        )}
      </View>
    </Pressable>
  );
}

const useStyles = createStyles(({ spacing, layout }) => ({
  row: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: spacing.md,
    minHeight: layout.controlHeight,
    paddingHorizontal: spacing.lg,
    paddingVertical: spacing.sm,
  },
  text: { flex: 1, gap: spacing.xxs },
  disabled: { opacity: layout.opacity.disabled },
}));
