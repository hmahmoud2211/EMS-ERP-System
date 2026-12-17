import { useTranslation } from 'react-i18next';
import { Pressable, View } from 'react-native';

import { createStyles } from '@/theme';

import { AppText } from './AppText';
import { IconTile, type IconTileProps } from './IconTile';

export interface ActivityItemProps {
  title: string;
  /** What it is about, such as the record's number. */
  detail?: string;
  /** When, formatted. */
  when: string;
  icon: IconTileProps['icon'];
  tone?: IconTileProps['tone'];
  /** Translated, for what the user hasn't seen: a dot, and read out. */
  fresh?: string;
  /** The last of the timeline: no line goes on from it. */
  last?: boolean;
  onPress?: () => void;
}

/** One thing that happened, on a timeline (DESIGN_SYSTEM §9): a line joins it to the next. */
export function ActivityItem({
  title,
  detail,
  when,
  icon,
  tone,
  fresh,
  last = false,
  onPress,
}: ActivityItemProps) {
  const { t } = useTranslation();
  const styles = useStyles();
  return (
    <Pressable
      onPress={onPress}
      disabled={!onPress}
      accessibilityRole={onPress ? 'button' : undefined}
      accessibilityLabel={[fresh, title, detail, when].filter(Boolean).join(t('app.listSeparator'))}
      style={({ pressed }) => [styles.item, pressed && styles.pressed]}
    >
      <View style={styles.rail}>
        <IconTile icon={icon} tone={tone} />
        {!last && <View style={styles.line} />}
      </View>
      <View style={[styles.text, !last && styles.apart]}>
        <View style={styles.heading}>
          <AppText variant="bodyStrong" numberOfLines={2} style={styles.title}>
            {title}
          </AppText>
          {fresh && <View style={styles.dot} />}
        </View>
        {detail && (
          <AppText variant="caption" tone="secondary" numberOfLines={2}>
            {detail}
          </AppText>
        )}
        <AppText variant="caption" tone="secondary">
          {when}
        </AppText>
      </View>
    </Pressable>
  );
}

const useStyles = createStyles(({ colors, spacing, radius, layout }) => ({
  item: { flexDirection: 'row', gap: spacing.md, minHeight: layout.minTouchTarget },
  pressed: { opacity: layout.opacity.pressed },
  rail: { alignItems: 'center', gap: spacing.xs },
  line: {
    flex: 1,
    width: spacing.xxs,
    borderRadius: radius.pill,
    backgroundColor: colors.border,
  },
  text: { flex: 1, gap: spacing.xxs },
  apart: { paddingBottom: spacing.lg },
  heading: { flexDirection: 'row', alignItems: 'center', gap: spacing.sm },
  title: { flexShrink: 1 },
  dot: {
    width: spacing.sm,
    height: spacing.sm,
    borderRadius: radius.pill,
    backgroundColor: colors.primary,
  },
}));
