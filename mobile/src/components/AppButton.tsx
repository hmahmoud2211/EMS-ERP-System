import { ActivityIndicator, Pressable, View } from 'react-native';

import { createStyles, useTheme } from '@/theme';

import { AppIcon, type AppIconName } from './AppIcon';
import { AppText, type TextTone } from './AppText';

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
}: AppButtonProps) {
  const styles = useStyles();
  const { colors, status } = useTheme();
  const inactive = disabled || loading;
  const tone: TextTone = TONES[variant];
  const content =
    tone === 'onPrimary' ? colors.onPrimary : tone === 'danger' ? status.danger.fg : colors.primary;
  return (
    <Pressable
      onPress={onPress}
      disabled={inactive}
      accessibilityRole="button"
      accessibilityLabel={accessibilityLabel}
      accessibilityHint={accessibilityHint}
      accessibilityState={{ disabled: inactive, busy: loading }}
      style={({ pressed }) => [
        styles.base,
        styles[variant],
        pressed && styles.pressed,
        inactive && styles.inactive,
      ]}
    >
      <View style={styles.row}>
        {loading ? (
          <ActivityIndicator color={content} />
        ) : (
          icon && <AppIcon name={icon} size="sm" color={content} />
        )}
        <AppText variant="label" tone={tone}>
          {label}
        </AppText>
      </View>
    </Pressable>
  );
}

const useStyles = createStyles(({ colors, status, spacing, radius, layout }) => ({
  base: {
    minHeight: layout.minTouchTarget,
    paddingHorizontal: spacing.lg,
    borderRadius: radius.md,
    justifyContent: 'center',
    alignItems: 'center',
  },
  row: { flexDirection: 'row', alignItems: 'center', gap: spacing.sm },
  primary: { backgroundColor: colors.primary },
  secondary: { borderWidth: layout.borderWidth.thin, borderColor: colors.borderStrong },
  tertiary: {},
  destructive: { borderWidth: layout.borderWidth.thin, borderColor: status.danger.border },
  pressed: { opacity: layout.opacity.pressed },
  inactive: { opacity: layout.opacity.disabled },
}));
