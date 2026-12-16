import { useState } from 'react';
import { Image, View } from 'react-native';

import { useFileUrl } from '@/hooks/useFileUrl';
import { createStyles } from '@/theme';

import { AppText } from './AppText';

export interface AppAvatarProps {
  /** The person's or record's display name; the avatar shows its initials. */
  name: string;
  size?: 'sm' | 'md' | 'lg';
  /** The person's photo, a stored file; the initials stay until it is there, or if it can't be. */
  photoId?: string | null;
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

const INITIALS = { sm: 'micro', md: 'label', lg: 'title' } as const;

/** A person's photo, or their initials, in a circle; also for organizations in lists and headers.
 * Decorative: the name beside it is what screen readers read. */
export function AppAvatar({ name, size = 'md', photoId }: AppAvatarProps) {
  const styles = useStyles();
  const url = useFileUrl(photoId);
  // The URL that failed, rather than a flag: a new one, such as of another photo, is tried.
  const [broken, setBroken] = useState<string | null>(null);
  return (
    <View
      style={[styles.circle, styles[size]]}
      accessibilityElementsHidden
      importantForAccessibility="no-hide-descendants"
    >
      {url !== null && url !== broken ? (
        <Image
          // `reload`: a photo is never read from, or left for, the device's own cache.
          source={{ uri: url, cache: 'reload' }}
          style={styles.photo}
          resizeMode="cover"
          onError={() => setBroken(url)}
          testID="avatar-photo"
        />
      ) : (
        <AppText variant={INITIALS[size]} tone="link">
          {initialsOf(name)}
        </AppText>
      )}
    </View>
  );
}

const useStyles = createStyles(({ colors, radius, iconSize }) => ({
  circle: {
    alignItems: 'center',
    justifyContent: 'center',
    overflow: 'hidden',
    borderRadius: radius.pill,
    backgroundColor: colors.primaryMuted,
  },
  sm: { width: iconSize.xl, height: iconSize.xl },
  md: { width: iconSize.xxl, height: iconSize.xxl },
  lg: { width: iconSize.emptyState, height: iconSize.emptyState },
  photo: { width: '100%', height: '100%' },
}));
