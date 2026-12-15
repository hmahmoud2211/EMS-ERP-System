import { Switch, View } from 'react-native';

import { createStyles, useTheme } from '@/theme';

import { AppText } from './AppText';

export interface AppSwitchProps {
  /** Translated; the switch's accessible name. */
  label: string;
  value: boolean;
  onValueChange: (value: boolean) => void;
  /** A line under the label that says what the setting does. */
  description?: string;
  disabled?: boolean;
}

/** An on/off setting: the label at the start edge, the switch at the end. */
export function AppSwitch({ label, value, onValueChange, description, disabled }: AppSwitchProps) {
  const styles = useStyles();
  const { colors } = useTheme();
  return (
    <View style={styles.row}>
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
}

const useStyles = createStyles(({ spacing, layout }) => ({
  row: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: spacing.md,
    minHeight: layout.rowHeight.default,
  },
  text: { flex: 1, gap: spacing.xxs },
  // React Native puts it at the top of the row on iOS.
  control: { alignSelf: 'center' },
}));
