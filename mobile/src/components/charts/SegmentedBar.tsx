import { useTranslation } from 'react-i18next';
import { View } from 'react-native';

import { useFormatters } from '@/localization';
import { createStyles, type StatusTone, useTheme } from '@/theme';

import { AppText } from '../AppText';

export interface BarPart {
  key: string;
  /** Translated: "On leave". */
  label: string;
  count: number;
  tone: StatusTone;
}

export interface SegmentedBarProps {
  /** At most six, in a fixed order, so each keeps its place and colour. */
  parts: readonly BarPart[];
}

/** One whole in its parts (DESIGN_SYSTEM §9): a thin bar, and under it each part's name and
 * count, so no colour stands alone. A part of nothing isn't drawn. */
export function SegmentedBar({ parts }: SegmentedBarProps) {
  const { t } = useTranslation();
  const styles = useStyles();
  const { status } = useTheme();
  const format = useFormatters();
  const shown = parts.filter(({ count }) => count > 0);
  return (
    <View style={styles.chart}>
      <View style={styles.bar}>
        {shown.map(({ key, count, tone }) => {
          const look = { flexGrow: count, backgroundColor: status[tone].solid };
          return <View key={key} style={[styles.part, look]} />;
        })}
      </View>
      <View style={styles.legend}>
        {shown.map(({ key, label, count, tone }) => {
          const value = format.number(count);
          const dot = { backgroundColor: status[tone].solid };
          return (
            <View
              key={key}
              style={styles.entry}
              accessible
              accessibilityLabel={t('dashboard.statLabel', { label, value })}
            >
              <View style={[styles.dot, dot]} />
              <AppText variant="caption" tone="secondary">
                {label}
              </AppText>
              <AppText variant="caption">{value}</AppText>
            </View>
          );
        })}
      </View>
    </View>
  );
}

const useStyles = createStyles(({ spacing, radius }) => ({
  chart: { gap: spacing.md },
  bar: { flexDirection: 'row', gap: spacing.xxs, height: spacing.sm + spacing.xxs },
  part: { flexBasis: 0, borderRadius: radius.pill },
  legend: {
    flexDirection: 'row',
    flexWrap: 'wrap',
    columnGap: spacing.lg,
    rowGap: spacing.xs,
  },
  entry: { flexDirection: 'row', alignItems: 'center', gap: spacing.xs },
  dot: { width: spacing.sm, height: spacing.sm, borderRadius: radius.pill },
}));
