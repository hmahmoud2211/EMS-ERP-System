import { Switch, View } from 'react-native';

import { createStyles, useTheme } from '@/theme';

import { AppText } from './AppText';
import { FieldSurface } from './FieldSurface';

export interface AppSwitchProps {
  /** Translated; the switch's accessible name. */
  label: string;
  value: boolean;
  onValueChange: (value: boolean) => void;
  /** A line under the label that says what the setting does. */
  description?: string;
  disabled?: boolean;
  /** `field` stands on its own, such as in a form; `row` is in a `ListGroup` or a list's card, and
   * `plain` in an `AppCard`, which have the surface. */
  variant?: 'field' | 'row' | 'plain';
}

/** An on/off setting: the label at the start edge, the switch at the end. */
export function AppSwitch({
  label,
  value,
  onValueChange,
  description,
  disabled,
  variant = 'field',
}: AppSwitchProps) {
  const styles = useStyles();
  const { colors } = useTheme();
  const row = (
    <View style={[styles.row, variant !== 'plain' && styles.padded]}>
      {/* The switch reads out the label and description itself, so they aren't heard twice. */}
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
      <Switch
        value={value}
        onValueChange={onValueChange}
        disabled={disabled}
        accessibilityLabel={label}
        accessibilityHint={description}
        trackColor={{ false: colors.borderStrong, true: colors.primary }}
        thumbColor={colors.surface}
        ios_backgroundColor={colors.borderStrong}
        style={styles.control}
      />
    </View>
  );
  return variant === 'field' ? <FieldSurface>{row}</FieldSurface> : row;
}

const useStyles = createStyles(({ spacing, layout }) => ({
  row: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: spacing.md,
    minHeight: layout.rowHeight.default,
  },
  padded: { paddingHorizontal: spacing.lg, paddingVertical: spacing.sm },
  text: { flex: 1, gap: spacing.xxs },
  // React Native puts it at the top of the row on iOS.
  control: { alignSelf: 'center' },
}));
