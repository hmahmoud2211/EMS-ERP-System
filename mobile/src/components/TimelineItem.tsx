import type { ReactNode } from 'react';
import { View } from 'react-native';

import { createStyles, type StatusTone } from '@/theme';

import type { AppIconName } from './AppIcon';
import { IconTile } from './IconTile';

export interface TimelineItemProps {
  icon: AppIconName;
  tone?: 'brand' | StatusTone;
  /** The last one has no line to a next. */
  last: boolean;
  children: ReactNode;
}

/** One of a few things in order, such as the steps of an approval: its mark at the start edge, with
 * a line to the next one's. The mark is decorative, so the text says the status too. */
export function TimelineItem({ icon, tone, last, children }: TimelineItemProps) {
  const styles = useStyles();
  return (
    <View style={styles.item}>
      <View style={styles.rail}>
        <IconTile icon={icon} tone={tone} />
        {!last && <View style={styles.line} />}
      </View>
      <View style={[styles.text, !last && styles.spaced]}>{children}</View>
    </View>
  );
}

const useStyles = createStyles(({ colors, spacing, radius }) => ({
  item: { flexDirection: 'row', gap: spacing.md },
  rail: { alignItems: 'center', gap: spacing.xs, paddingBottom: spacing.xs },
  line: {
    flex: 1,
    width: spacing.xxs,
    borderRadius: radius.pill,
    backgroundColor: colors.track,
  },
  text: { flex: 1, gap: spacing.xxs },
  spaced: { paddingBottom: spacing.lg },
}));
