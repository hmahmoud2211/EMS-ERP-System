import { View } from 'react-native';

import { createStyles } from '@/theme';

import { AppText } from './AppText';

export interface AppAvatarProps {
  /** The person's or record's display name; the avatar shows its initials. */
  name: string;
  size?: 'sm' | 'md';
}

/** Up to two initials, from the first two words (Arabic names work the same way). */
export function initialsOf(name: string): string {
  return name
    .trim()
    .split(/\s+/)
    .slice(0, 2)
    .map((word) => Array.from(word)[0] ?? '')
    .join('')
    .toUpperCase();
}

/** Initials in a circle, for people and organizations in lists and headers. Decorative: the
 * name beside it is what screen readers read. */
export function AppAvatar({ name, size = 'md' }: AppAvatarProps) {
  const styles = useStyles();
  return (
    <View
      style={[styles.circle, styles[size]]}
      accessibilityElementsHidden
      importantForAccessibility="no-hide-descendants"
    >
      <AppText variant={size === 'sm' ? 'micro' : 'label'} tone="link">
        {initialsOf(name)}
      </AppText>
    </View>
  );
}

const useStyles = createStyles(({ colors, radius, iconSize }) => ({
  circle: {
    alignItems: 'center',
    justifyContent: 'center',
    borderRadius: radius.pill,
    backgroundColor: colors.primaryMuted,
  },
  sm: { width: iconSize.xl, height: iconSize.xl },
  md: { width: iconSize.xxl, height: iconSize.xxl },
}));
