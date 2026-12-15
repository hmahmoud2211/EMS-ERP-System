import type { ReactNode } from 'react';
import { useTranslation } from 'react-i18next';
import { Pressable, View } from 'react-native';

import { createStyles } from '@/theme';

import { AppIcon, type AppIconName } from './AppIcon';
import { AppText } from './AppText';

export interface ListItemProps {
  title: string;
  subtitle?: string;
  /** A short third line, such as when it happened; formatted already. */
  meta?: string;
  /** A leading icon; pass `leading` instead for an avatar. */
  icon?: AppIconName;
  leading?: ReactNode;
  /** A trailing value, such as a count or a date, already formatted. */
  value?: string;
  /** A trailing element, such as a StatusBadge. */
  trailing?: ReactNode;
  /** Makes the row a button with a chevron, mirrored right to left. */
  onPress?: () => void;
  /** Read out for a pressable row. Defaults to the texts; give one when
   * `trailing` or `leading` says something, such as a status. */
  accessibilityLabel?: string;
  accessibilityHint?: string;
  /** Marks the row as chosen, for option lists. */
  selected?: boolean;
}

/** A list row (DESIGN_SYSTEM §9): 56 points, or 72 with a subtitle. */
export function ListItem({
  title,
  subtitle,
  meta,
  icon,
  leading,
  value,
  trailing,
  onPress,
  accessibilityLabel,
  accessibilityHint,
  selected,
}: ListItemProps) {
  const { t } = useTranslation();
  const styles = useStyles();
  const content = (
    <>
      {leading ?? (icon && <AppIcon name={icon} size="lg" />)}
      <View style={styles.text}>
        <AppText variant="bodyStrong" numberOfLines={2}>
          {title}
        </AppText>
        {subtitle && (
          <AppText variant="caption" tone="secondary" numberOfLines={2}>
            {subtitle}
          </AppText>
        )}
        {meta && (
          <AppText variant="caption" tone="secondary" numberOfLines={1}>
            {meta}
          </AppText>
        )}
      </View>
      {value && (
        <AppText variant="caption" tone="secondary" numberOfLines={2} style={styles.value}>
          {value}
        </AppText>
      )}
      {trailing && <View style={styles.trailing}>{trailing}</View>}
      {selected && <AppIcon name="check" />}
      {onPress && selected === undefined && <AppIcon name="chevron-right" />}
    </>
  );
  const rowStyle = [styles.row, subtitle ? styles.twoLine : styles.oneLine];
  if (!onPress) return <View style={rowStyle}>{content}</View>;
  return (
    <Pressable
      onPress={onPress}
      accessibilityRole="button"
      // Named explicitly: iOS would otherwise read the icons' glyphs into the row's name.
      accessibilityLabel={
        accessibilityLabel ??
        [title, subtitle, meta, value].filter(Boolean).join(t('app.listSeparator'))
      }
      accessibilityHint={accessibilityHint}
      accessibilityState={selected === undefined ? undefined : { selected }}
      style={({ pressed }) => [...rowStyle, pressed && styles.pressed]}
    >
      {content}
    </Pressable>
  );
}

const useStyles = createStyles(({ colors, spacing, layout }) => ({
  row: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: spacing.md,
    paddingHorizontal: spacing.lg,
    paddingVertical: spacing.sm,
    backgroundColor: colors.surface,
  },
  oneLine: { minHeight: layout.rowHeight.default },
  twoLine: { minHeight: layout.rowHeight.twoLine },
  pressed: { backgroundColor: colors.surfaceMuted },
  text: { flex: 1, gap: spacing.xxs },
  // A long value wraps before it squeezes the title.
  value: { maxWidth: '60%' },
  // In line with the chevron, whatever the element's own alignment.
  trailing: { alignSelf: 'center' },
}));
