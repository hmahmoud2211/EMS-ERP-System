import { type ComponentRef, type ReactNode, useRef } from 'react';
import { useTranslation } from 'react-i18next';
import { ScrollView, View } from 'react-native';

import { useScreenInsets } from '@/hooks/useScreenFrame';
import { createStyles, type StatusTone, useTheme } from '@/theme';

import { AppText } from './AppText';

export interface BoardColumn {
  key: string;
  /** Translated, or a record's own name: the status that the column stands for. */
  title: string;
  /** Formatted: how many there are in all, which may be more than the column shows. */
  count: string;
  /** Under the title, formatted, such as what they are worth. */
  detail?: string;
  tone?: StatusTone;
  /** Its cards, and what it says without any. */
  body: ReactNode;
}

export interface BoardProps {
  /** In the order that records go through them. */
  columns: readonly BoardColumn[];
}

/**
 * Records in columns by their status (DESIGN_SYSTEM §9), side by side in the reading direction: a
 * swipe goes to the next column, and the page scrolls through the longest one. A column has a few
 * cards and the way to the rest, so nothing here needs a list's virtualization.
 */
export function Board({ columns }: BoardProps) {
  const { t } = useTranslation();
  const styles = useStyles();
  const { direction, layout, spacing } = useTheme();
  const { side } = useScreenInsets();
  const bleed = { marginHorizontal: -side };
  const gutter = { paddingHorizontal: side };
  const board = useRef<ComponentRef<typeof ScrollView>>(null);
  const width = useRef(0);
  // Right to left, iOS opens a scroll view at its far end, and `scrollToEnd` leads to where it
  // starts. Only a new width does: cards that arrive must not move who has scrolled on.
  const toStart = (contentWidth: number) => {
    if (direction !== 'rtl' || width.current === contentWidth) return;
    width.current = contentWidth;
    board.current?.scrollToEnd({ animated: false });
  };
  return (
    <ScrollView
      ref={board}
      horizontal
      showsHorizontalScrollIndicator={false}
      onContentSizeChange={toStart}
      snapToInterval={layout.boardColumn + spacing.md}
      decelerationRate="fast"
      keyboardShouldPersistTaps="handled"
      style={[styles.board, bleed]}
      contentContainerStyle={[styles.columns, gutter]}
    >
      {columns.map(({ key, title, count, detail, tone = 'neutral', body }) => (
        <View key={key} style={styles.column}>
          <View
            style={styles.heading}
            accessible
            accessibilityRole="header"
            accessibilityLabel={[title, count, detail].filter(Boolean).join(t('app.listSeparator'))}
          >
            <View style={styles.name}>
              <View style={[styles.dot, styles[tone]]} />
              <AppText variant="bodyStrong" numberOfLines={1} style={styles.title}>
                {title}
              </AppText>
              <AppText variant="label" tone="secondary">
                {count}
              </AppText>
            </View>
            {detail ? (
              <AppText variant="caption" tone="secondary" numberOfLines={2}>
                {detail}
              </AppText>
            ) : null}
          </View>
          {body}
        </View>
      ))}
    </ScrollView>
  );
}

const useStyles = createStyles(({ colors, spacing, radius, layout, status }) => ({
  board: { flexGrow: 0 },
  columns: { gap: spacing.md, alignItems: 'flex-start' },
  column: {
    width: layout.boardColumn,
    gap: spacing.sm,
    padding: spacing.sm,
    borderRadius: radius.lg,
    backgroundColor: colors.surfaceMuted,
  },
  heading: { gap: spacing.xxs, paddingHorizontal: spacing.xs, paddingVertical: spacing.xs },
  name: { flexDirection: 'row', alignItems: 'center', gap: spacing.sm },
  title: { flex: 1 },
  dot: { width: spacing.sm, height: spacing.sm, borderRadius: radius.pill },
  neutral: { backgroundColor: status.neutral.solid },
  info: { backgroundColor: status.info.solid },
  success: { backgroundColor: status.success.solid },
  warning: { backgroundColor: status.warning.solid },
  danger: { backgroundColor: status.danger.solid },
  accent: { backgroundColor: status.accent.solid },
}));
