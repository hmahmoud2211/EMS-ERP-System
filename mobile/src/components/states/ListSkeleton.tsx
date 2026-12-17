import { View } from 'react-native';

import { createStyles } from '@/theme';

import { SkeletonBlock } from './SkeletonBlock';
import { SkeletonLoader } from './SkeletonLoader';

export interface ListSkeletonProps {
  rows?: number;
  /** Rows with a second line, as in lists with subtitles. */
  twoLine?: boolean;
  /** Each row on its own card, as in `DataList`; a widget's rows have none. */
  cards?: boolean;
}

/** Placeholder rows in the shape of `ListItem`, while a list loads. */
export function ListSkeleton({ rows = 6, twoLine = false, cards = false }: ListSkeletonProps) {
  const styles = useStyles();
  return (
    <SkeletonLoader>
      <View style={styles.rows}>
        {Array.from({ length: rows }, (_, index) => (
          <View
            key={index}
            style={[styles.row, twoLine ? styles.twoLine : styles.oneLine, cards && styles.card]}
          >
            <SkeletonBlock shape="icon" />
            <View style={styles.lines}>
              <SkeletonBlock width="wide" />
              {twoLine && <SkeletonBlock width="half" />}
            </View>
          </View>
        ))}
      </View>
    </SkeletonLoader>
  );
}

const useStyles = createStyles(({ colors, spacing, radius, layout }) => ({
  rows: { gap: spacing.sm },
  row: { flexDirection: 'row', alignItems: 'center', gap: spacing.md },
  card: {
    paddingHorizontal: spacing.lg,
    borderRadius: radius.lg,
    borderWidth: layout.borderWidth.thin,
    borderColor: colors.border,
    backgroundColor: colors.surfaceElevated,
  },
  oneLine: { minHeight: layout.rowHeight.default },
  twoLine: { minHeight: layout.rowHeight.twoLine },
  lines: { flex: 1, gap: spacing.sm },
}));
