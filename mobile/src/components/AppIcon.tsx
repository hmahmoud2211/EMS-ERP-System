import MaterialCommunityIcons from '@expo/vector-icons/MaterialCommunityIcons';

import { createStyles, type IconSizeToken, useTheme } from '@/theme';

/** The icons the app may use (DESIGN_SYSTEM §5): an allowlist, so a typo fails the type check. */
export const APP_ICONS = [
  'account-group-outline',
  'account-outline',
  'alert-circle-outline',
  'badge-account-outline',
  'cellphone',
  'check',
  'chevron-down',
  'chevron-right',
  'close-circle',
  'cloud-off-outline',
  'dots-horizontal',
  'earth',
  'home-variant-outline',
  'inbox-outline',
  'information-outline',
  'key-outline',
  'lock-outline',
  'logout',
  'magnify',
  'monitor',
  'numeric',
  'office-building-outline',
  'open-in-new',
  'pencil-outline',
  'share-variant',
  'shield-account-outline',
  'sitemap-outline',
  'tablet',
  'theme-light-dark',
  'translate',
  'tune-variant',
  'two-factor-authentication',
  'update',
  'view-grid-outline',
] as const;

export type AppIconName = (typeof APP_ICONS)[number];

// Directional glyphs flip in right-to-left layouts; everything else keeps its shape.
const MIRRORED: ReadonlySet<AppIconName> = new Set(['chevron-right', 'logout']);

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
  const mirrored = theme.direction === 'rtl' && MIRRORED.has(name);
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
