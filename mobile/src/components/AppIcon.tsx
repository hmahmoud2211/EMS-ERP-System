import MaterialCommunityIcons from '@expo/vector-icons/MaterialCommunityIcons';

import { createStyles, type IconSizeToken, useTheme } from '@/theme';

/** The icons the app may use (DESIGN_SYSTEM §5): an allowlist, so a typo fails the type check. */
export const APP_ICONS = [
  'account-arrow-up-outline',
  'account-cancel-outline',
  'account-check-outline',
  'account-group-outline',
  'account-multiple-outline',
  'account-off-outline',
  'account-outline',
  'account-reactivate-outline',
  'account-tie-outline',
  'alert-circle-outline',
  'badge-account-horizontal-outline',
  'badge-account-outline',
  'briefcase-outline',
  'calendar',
  'cancel',
  'cellphone',
  'check',
  'check-circle-outline',
  'checkbox-blank-outline',
  'checkbox-marked',
  'chevron-down',
  'chevron-right',
  'clipboard-text-clock-outline',
  'close-circle',
  'cloud-off-outline',
  'cog-outline',
  'delete-outline',
  'domain',
  'dots-horizontal',
  'earth',
  'file-tree-outline',
  'fingerprint',
  'flag-outline',
  'form-textbox-password',
  'history',
  'home-variant-outline',
  'inbox-outline',
  'information-outline',
  'key-outline',
  'link-variant',
  'lock-open-outline',
  'lock-outline',
  'login',
  'logout',
  'magnify',
  'map-marker-outline',
  'monitor',
  'numeric',
  'office-building-outline',
  'open-in-new',
  'palette-outline',
  'pause-circle-outline',
  'pencil-outline',
  'play-circle-outline',
  'plus',
  'puzzle-outline',
  'radiobox-blank',
  'radiobox-marked',
  'share-variant',
  'shield-account-outline',
  'shield-alert-outline',
  'shield-check-outline',
  'shield-key-outline',
  'shield-off-outline',
  'sitemap-outline',
  'tablet',
  'theme-light-dark',
  'toggle-switch-outline',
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
