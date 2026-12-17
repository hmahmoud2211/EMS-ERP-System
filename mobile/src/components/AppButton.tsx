import { ActivityIndicator, View } from 'react-native';

import { createStyles, useTheme } from '@/theme';

import { AppIcon, type AppIconName } from './AppIcon';
import { AppText, type TextTone } from './AppText';
import { PressableScale } from './PressableScale';

export type ButtonVariant = 'primary' | 'secondary' | 'tertiary' | 'destructive';

export interface AppButtonProps {
  /** A translated verb: "Sign in", not "OK". */
  label: string;
  onPress: () => void;
  variant?: ButtonVariant;
  icon?: AppIconName;
  /** Shows a spinner and blocks presses while a request runs (no double submit). */
  loading?: boolean;
  disabled?: boolean;
  /** Read out instead of `label` where that needs its context, such as which field it adds to. */
  accessibilityLabel?: string;
  accessibilityHint?: string;
  /** Fills the width it is given, such as the one button of a footer. */
  wide?: boolean;
}

const TONES: Record<ButtonVariant, TextTone> = {
  primary: 'onPrimary',
  secondary: 'link',
  tertiary: 'link',
  destructive: 'danger',
};

/** Buttons (DESIGN_SYSTEM §9): 44-point targets, one primary per screen or section. */
export function AppButton({
  label,
  onPress,
  variant = 'primary',
  icon,
  loading = false,
  disabled = false,
  accessibilityLabel = label,
  accessibilityHint,
  wide = false,
}: AppButtonProps) {
  const styles = useStyles();
  const { colors, status } = useTheme();
  const inactive = disabled || loading;
  const tone: TextTone = TONES[variant];
  const content =
    tone === 'onPrimary' ? colors.onPrimary : tone === 'danger' ? status.danger.fg : colors.primary;
  return (
    <PressableScale
      onPress={onPress}
      disabled={inactive}
      accessibilityRole="button"
      accessibilityLabel={accessibilityLabel}
      accessibilityHint={accessibilityHint}
      accessibilityState={{ disabled: inactive, busy: loading }}
      style={[styles.base, styles[variant], wide && styles.wide, inactive && styles.inactive]}
    >
      <View style={styles.row}>
        {loading ? (
          <ActivityIndicator color={content} />
        ) : (
          icon && <AppIcon name={icon} size="sm" color={content} />
        )}
        <AppText
          variant={variant === 'tertiary' ? 'label' : 'bodyStrong'}
          tone={tone}
          align="center"
          style={styles.label}
        >
          {label}
        </AppText>
      </View>
    </PressableScale>
  );
}

const useStyles = createStyles(({ colors, status, spacing, radius, layout, elevation }) => ({
  base: {
    minHeight: layout.controlHeight,
    paddingHorizontal: spacing.xl,
    paddingVertical: spacing.xs,
    borderRadius: radius.md,
    justifyContent: 'center',
    alignItems: 'center',
  },
  row: { flexDirection: 'row', alignItems: 'center', gap: spacing.sm },
  // A long label, or a large text size, takes a second line inside the button.
  label: { flexShrink: 1 },
  wide: { flex: 1 },
  primary: { backgroundColor: colors.primary, ...elevation.level0 },
  secondary: { backgroundColor: colors.primaryMuted },
  // A quiet button beside a heading: no taller than a touch target needs.
  tertiary: { minHeight: layout.minTouchTarget, paddingHorizontal: spacing.sm },
  destructive: { backgroundColor: status.danger.bg },
  inactive: { opacity: layout.opacity.disabled },
}));
