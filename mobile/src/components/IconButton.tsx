import { View } from 'react-native';

import { createStyles, useTheme } from '@/theme';

import { AppIcon, type AppIconName } from './AppIcon';
import { PressableScale } from './PressableScale';

export interface IconButtonProps {
  icon: AppIconName;
  /** Translated: what it does, as nothing else says it. */
  label: string;
  onPress: () => void;
  disabled?: boolean;
  /** On a soft round surface, in a header or a sheet; `plain` beside what it belongs to. */
  variant?: 'plain' | 'surface';
  /** Something waits there: a dot, which `label` should say too. */
  dot?: boolean;
}

/** A button that is only an icon, where the icon is a familiar one, such as an arrow. */
export function IconButton({
  icon,
  label,
  onPress,
  disabled = false,
  variant = 'plain',
  dot = false,
}: IconButtonProps) {
  const styles = useStyles();
  const { colors } = useTheme();
  return (
    <PressableScale
      onPress={onPress}
      accessibilityRole="button"
      accessibilityLabel={label}
      accessibilityState={{ disabled }}
      disabled={disabled}
      style={[styles.button, styles[variant], disabled && styles.disabled]}
    >
      <AppIcon
        name={icon}
        size="lg"
        color={variant === 'surface' ? colors.textPrimary : undefined}
      />
      {dot && <View style={styles.dot} />}
    </PressableScale>
  );
}

const useStyles = createStyles(({ colors, status, spacing, radius, layout }) => ({
  button: {
    width: layout.minTouchTarget,
    height: layout.minTouchTarget,
    alignItems: 'center',
    justifyContent: 'center',
    borderRadius: radius.pill,
  },
  plain: {},
  surface: {
    borderWidth: layout.borderWidth.thin,
    borderColor: colors.border,
    backgroundColor: colors.surfaceElevated,
  },
  disabled: { opacity: layout.opacity.disabled },
  dot: {
    position: 'absolute',
    top: spacing.sm,
    end: spacing.sm,
    width: spacing.sm + spacing.xxs,
    height: spacing.sm + spacing.xxs,
    borderRadius: radius.pill,
    borderWidth: layout.borderWidth.focus,
    borderColor: colors.surfaceElevated,
    backgroundColor: status.danger.solid,
  },
}));
