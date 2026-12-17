import { useState } from 'react';
import { Image, View } from 'react-native';

import { useFileUrl } from '@/hooks/useFileUrl';
import { createStyles, type StatusTone, useTheme } from '@/theme';

import { AppText } from './AppText';

export interface AppAvatarProps {
  /** The person's or record's display name; the avatar shows its initials. */
  name: string;
  size?: 'sm' | 'md' | 'lg';
  /** The person's photo, a stored file; the initials stay until it is there, or if it can't be. */
  photoId?: string | null;
}

/** The Arabic article, where a word goes on after it: every such word would begin with alef. */
const ARTICLE = /^ال(?=..)/u;

/** Up to two initials, from the first two words; an Arabic word's is the one after its article. */
export function initialsOf(name: string): string {
  return name
    .trim()
    .split(/\s+/)
    .slice(0, 2)
    .map((word) => Array.from(word.replace(ARTICLE, ''))[0] ?? '')
    .join('')
    .toUpperCase();
}

const INITIALS = { sm: 'micro', md: 'label', lg: 'title' } as const;
const TONES: readonly StatusTone[] = ['info', 'accent', 'success', 'warning'];

/** A colour for the name, always the same one, to tell the people of a list apart. */
function toneOf(name: string): StatusTone {
  let sum = 0;
  for (const letter of name.trim()) sum += letter.codePointAt(0) ?? 0;
  return TONES[sum % TONES.length]!;
}

/** A person's photo, or their initials, in a circle; also for organizations in lists and headers.
 * Decorative: the name beside it is what screen readers read. */
export function AppAvatar({ name, size = 'md', photoId }: AppAvatarProps) {
  const styles = useStyles();
  const { status } = useTheme();
  const { fg, bg } = status[toneOf(name)];
  const tint = { backgroundColor: bg };
  const ink = { color: fg };
  const url = useFileUrl(photoId);
  // The URL that failed, rather than a flag: a new one, such as of another photo, is tried.
  const [broken, setBroken] = useState<string | null>(null);
  return (
    <View
      style={[styles.circle, styles[size], tint]}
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
        <AppText variant={INITIALS[size]} style={ink}>
          {initialsOf(name)}
        </AppText>
      )}
    </View>
  );
}

const useStyles = createStyles(({ radius, iconSize }) => ({
  circle: {
    alignItems: 'center',
    justifyContent: 'center',
    overflow: 'hidden',
    borderRadius: radius.pill,
  },
  sm: { width: iconSize.xl, height: iconSize.xl },
  md: { width: iconSize.xxl, height: iconSize.xxl },
  lg: { width: iconSize.emptyState, height: iconSize.emptyState },
  photo: { width: '100%', height: '100%' },
}));
