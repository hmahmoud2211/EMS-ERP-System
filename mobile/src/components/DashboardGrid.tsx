import { Children, isValidElement, type ReactNode } from 'react';
import { View } from 'react-native';

import { type Breakpoint, createStyles, useBreakpoint } from '@/theme';

export interface DashboardGridProps {
  /** The widgets, in order; empty slots (`false`, `null`) are skipped. */
  children: ReactNode;
  testID?: string;
}

/** Columns per window size (DESIGN_SYSTEM §5): one on a phone, two or three on a tablet. */
export const DASHBOARD_COLUMNS: Record<Breakpoint, number> = {
  phone: 1,
  tablet: 2,
  largeTablet: 3,
};

/**
 * The dashboard's grid (Rule §4): widgets fill rows of equal columns, start to end, so the
 * order follows the reading direction. A last row that isn't full keeps the columns' width.
 */
export function DashboardGrid({ children, testID }: DashboardGridProps) {
  const styles = useStyles();
  const columns = DASHBOARD_COLUMNS[useBreakpoint()];
  const widgets = Children.toArray(children).filter(isValidElement);
  const rows = Array.from({ length: Math.ceil(widgets.length / columns) }, (_, row) =>
    widgets.slice(row * columns, row * columns + columns),
  );
  return (
    <View style={styles.grid} testID={testID}>
      {rows.map((row, index) => (
        <View key={index} style={styles.row}>
          {Array.from({ length: columns }, (_, column) => (
            <View key={column} style={styles.cell}>
              {row[column]}
            </View>
          ))}
        </View>
      ))}
    </View>
  );
}

const useStyles = createStyles(({ spacing }) => ({
  grid: { gap: spacing.lg },
  row: { flexDirection: 'row', gap: spacing.lg },
  cell: { flex: 1 },
}));
