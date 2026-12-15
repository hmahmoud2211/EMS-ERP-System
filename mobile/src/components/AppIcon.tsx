import MaterialCommunityIcons from '@expo/vector-icons/MaterialCommunityIcons';

import { APP_ICONS, type AppIconName, MIRRORED_ICONS } from '@/constants/icons';
import { createStyles, type IconSizeToken, useTheme } from '@/theme';

export { APP_ICONS, type AppIconName };

export interface AppIconProps {
  name: AppIconName;
  size?: IconSizeToken;
  /** Defaults to the secondary text colour. */
  color?: string;
  /** Only for an icon that stands alone; an icon beside its text is hidden from screen readers. */
  accessibilityLabel?: string;
}

export function AppIcon({ name, size = 'md', color, accessibilityLabel }: AppIconProps) {
  const theme = useTheme();
  const styles = useStyles();
  const mirrored = theme.direction === 'rtl' && MIRRORED_ICONS.has(name);
  return (
    <MaterialCommunityIcons
      name={name}
      size={theme.iconSize[size]}
      color={color ?? theme.colors.textSecondary}
      style={mirrored ? styles.mirrored : undefined}
      accessible={accessibilityLabel !== undefined}
      accessibilityLabel={accessibilityLabel}
      importantForAccessibility={accessibilityLabel ? 'yes' : 'no-hide-descendants'}
    />
  );
}

const useStyles = createStyles(() => ({
  mirrored: { transform: [{ scaleX: -1 }] },
}));
