import type { ReactNode } from 'react';
import { View } from 'react-native';

import { createStyles } from '@/theme';

import { AppAvatar } from './AppAvatar';
import { AppText } from './AppText';
import { LtrText } from './LtrText';

export interface IdentityHeaderProps {
  /** A person's or an account's name; also the avatar's initials. */
  name: string;
  /** Their photo, a stored file (`AppAvatar`). */
  photoId?: string | null;
  /** A second line, such as an email address, shown left to right. */
  detail?: string | null;
  /** Badges under the name, such as a status. */
  children?: ReactNode;
}

/** The top of a person's details (DESIGN_SYSTEM §9): the avatar, the name as the heading, and more. */
export function IdentityHeader({ name, photoId, detail, children }: IdentityHeaderProps) {
  const styles = useStyles();
  return (
    <View style={styles.identity}>
      <AppAvatar name={name} size="lg" photoId={photoId} />
      <View style={styles.names}>
        <AppText variant="title" accessibilityRole="header">
          {name}
        </AppText>
        {detail ? <LtrText tone="secondary">{detail}</LtrText> : null}
        {children ? <View style={styles.badges}>{children}</View> : null}
      </View>
    </View>
  );
}

const useStyles = createStyles(({ colors, spacing, radius, layout, elevation }) => ({
  identity: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: spacing.lg,
    padding: spacing.lg,
    borderRadius: radius.xl,
    borderWidth: layout.borderWidth.thin,
    borderColor: colors.border,
    backgroundColor: colors.surfaceElevated,
    ...elevation.level2,
  },
  names: { flex: 1, gap: spacing.xxs },
  badges: { flexDirection: 'row', flexWrap: 'wrap', gap: spacing.xs },
}));
