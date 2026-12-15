import { useTranslation } from 'react-i18next';
import { View } from 'react-native';

import { useDelayed } from '@/hooks/useDelayed';
import { createStyles } from '@/theme';

// Skeletons wait this long, so a quick answer never flashes one (DESIGN_SYSTEM §9).
const SKELETON_DELAY_MS = 300;

export interface ListSkeletonProps {
  rows?: number;
  /** Rows with a second line, as in lists with subtitles. */
  twoLine?: boolean;
}

/** Placeholder rows in the shape of `ListItem`, while a list loads. */
export function ListSkeleton({ rows = 6, twoLine = false }: ListSkeletonProps) {
  const { t } = useTranslation();
  const styles = useStyles();
  const visible = useDelayed(SKELETON_DELAY_MS);
  return (
    <View accessible accessibilityRole="progressbar" accessibilityLabel={t('app.loading')}>
      {visible &&
        Array.from({ length: rows }, (_, index) => (
          <View key={index} style={[styles.row, twoLine ? styles.twoLine : styles.oneLine]}>
            <View style={styles.leading} />
            <View style={styles.lines}>
              <View style={[styles.bar, styles.title]} />
              {twoLine && <View style={[styles.bar, styles.subtitle]} />}
            </View>
          </View>
        ))}
    </View>
  );
}

const useStyles = createStyles(({ colors, spacing, radius, layout, iconSize, typography }) => ({
  row: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: spacing.md,
    paddingHorizontal: spacing.lg,
  },
  oneLine: { minHeight: layout.rowHeight.default },
  twoLine: { minHeight: layout.rowHeight.twoLine },
  leading: {
    width: iconSize.lg,
    height: iconSize.lg,
    borderRadius: radius.pill,
    backgroundColor: colors.surfaceMuted,
  },
  lines: { flex: 1, gap: spacing.xs },
  bar: { borderRadius: radius.sm, backgroundColor: colors.surfaceMuted },
  title: { height: typography.body.fontSize, width: '60%' },
  subtitle: { height: typography.caption.fontSize, width: '40%' },
}));
