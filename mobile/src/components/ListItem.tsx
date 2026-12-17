import { type ReactNode, use } from 'react';
import { useTranslation } from 'react-i18next';
import { Pressable, View } from 'react-native';

import { RowIconContext } from '@/hooks/rowIcon';
import { createStyles, useTheme } from '@/theme';

import { AppAvatar } from './AppAvatar';
import { AppIcon, type AppIconName } from './AppIcon';
import { AppText } from './AppText';
import { IconTile } from './IconTile';
import { type SwipeAction, SwipeRow } from './SwipeRow';

const SWIPE = 'swipe';

export interface ListItemProps {
  title: string;
  subtitle?: string;
  /** A short third line, such as when it happened; formatted already. */
  meta?: string;
  /** A leading icon, in a list its records' unless this is another one, or null for none. */
  icon?: AppIconName | null;
  /** For an action that takes something away: its icon and its name in red. */
  tone?: 'danger';
  /** The title is a person's name: their initials lead instead of an icon. */
  person?: boolean;
  leading?: ReactNode;
  /** A trailing value, such as a count or a date, already formatted. */
  value?: string;
  /** A trailing element, such as a StatusBadge. */
  trailing?: ReactNode;
  /** Makes the row a button, with a chevron unless `trailing` stands where it would: a name needs
   * the room more. */
  onPress?: () => void;
  /** Read out for the row as a whole. A pressable one defaults to the texts; give one when
   * `trailing` or `leading` says something, such as a status. */
  accessibilityLabel?: string;
  accessibilityHint?: string;
  /** Marks the row as chosen, for option lists. */
  selected?: boolean;
  /** For a pressable row: one quick action behind it, which a screen reader offers too. */
  swipe?: SwipeAction;
}

/** A list row (DESIGN_SYSTEM §9): 56 points, or 72 with a subtitle. What holds it draws the
 * surface: a `ListGroup`, a `DataList`'s card, or a sheet. */
export function ListItem({
  title,
  subtitle,
  meta,
  icon,
  tone,
  person,
  leading,
  value,
  trailing,
  onPress,
  accessibilityLabel,
  accessibilityHint,
  selected,
  swipe,
}: ListItemProps) {
  const { t } = useTranslation();
  const styles = useStyles();
  const { colors } = useTheme();
  const listIcon = use(RowIconContext);
  const ownIcon = icon === undefined ? listIcon : icon;
  const content = (
    <>
      {leading ??
        (person ? <AppAvatar name={title} /> : ownIcon && <IconTile icon={ownIcon} tone={tone} />)}
      <View style={styles.text}>
        <AppText variant="bodyStrong" tone={tone} numberOfLines={2}>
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
      {selected && <AppIcon name="check" color={colors.primary} />}
      {onPress && !trailing && selected === undefined && <AppIcon name="chevron-right" />}
    </>
  );
  const rowStyle = [styles.row, subtitle ? styles.twoLine : styles.oneLine];
  if (!onPress) {
    return (
      <View
        style={rowStyle}
        accessible={accessibilityLabel !== undefined}
        accessibilityLabel={accessibilityLabel}
      >
        {content}
      </View>
    );
  }
  const row = (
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
      accessibilityActions={swipe && [{ name: SWIPE, label: swipe.label }]}
      onAccessibilityAction={swipe && (() => swipe.onPress())}
      style={({ pressed }) => [...rowStyle, pressed && styles.pressed]}
    >
      {content}
    </Pressable>
  );
  return swipe ? <SwipeRow action={swipe}>{row}</SwipeRow> : row;
}

const useStyles = createStyles(({ colors, spacing, layout }) => ({
  row: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: spacing.md,
    paddingHorizontal: spacing.lg,
    paddingVertical: spacing.sm,
  },
  oneLine: { minHeight: layout.rowHeight.default },
  twoLine: { minHeight: layout.rowHeight.twoLine },
  pressed: { backgroundColor: colors.surfaceMuted },
  text: { flex: 1, gap: spacing.xxs },
  // A long value wraps before it squeezes the title.
  value: { maxWidth: '60%' },
  // In the middle, whatever the element's own alignment.
  trailing: { alignSelf: 'center' },
}));
