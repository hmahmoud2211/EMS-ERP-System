import { useTranslation } from 'react-i18next';
import { Pressable, View } from 'react-native';

import { AppText } from '@/components';
import { createStyles, useTheme } from '@/theme';

import type { TimelineRowLook } from '../hooks/useTimeline';

const percent = (share: number) => `${share * 100}%` as const;

/** A part, a task, or a milestone on the timeline: its name and days in words, and under them its
 * bar on the width that all of them share, with a line where today is. */
export function TimelineBarRow({ title, days, tone, place, today, press }: TimelineRowLook) {
  const { t } = useTranslation();
  const styles = useStyles();
  const { status } = useTheme();
  const bar = place && {
    start: percent(place.start),
    width: percent(place.length),
    backgroundColor: status[tone].solid,
  };
  const line = today !== null && { start: percent(today) };
  return (
    <Pressable
      onPress={press ?? undefined}
      disabled={!press}
      accessible
      accessibilityRole={press ? 'button' : undefined}
      accessibilityLabel={[title, days].join(t('app.listSeparator'))}
      style={({ pressed }) => [styles.row, pressed && styles.pressed]}
    >
      <AppText variant="bodyStrong" numberOfLines={2}>
        {title}
      </AppText>
      <AppText variant="caption" tone="secondary" numberOfLines={2}>
        {days}
      </AppText>
      <View style={styles.track}>
        {bar && <View style={[styles.bar, bar]} />}
        {line && <View style={[styles.today, line]} />}
      </View>
    </Pressable>
  );
}

const useStyles = createStyles(({ colors, spacing, radius, layout }) => ({
  row: { gap: spacing.xs, paddingHorizontal: spacing.lg, paddingVertical: spacing.md },
  pressed: { backgroundColor: colors.surfaceMuted },
  track: {
    height: spacing.md,
    marginTop: spacing.xs,
    borderRadius: radius.pill,
    backgroundColor: colors.surfaceMuted,
  },
  // A day in a long project is still seen.
  bar: {
    position: 'absolute',
    top: 0,
    bottom: 0,
    minWidth: spacing.sm,
    borderRadius: radius.pill,
  },
  today: {
    position: 'absolute',
    top: -spacing.xxs,
    bottom: -spacing.xxs,
    width: layout.borderWidth.focus,
    backgroundColor: colors.textPrimary,
  },
}));
