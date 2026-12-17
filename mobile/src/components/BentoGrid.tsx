import { Children, isValidElement, type ReactElement, type ReactNode } from 'react';
import { View } from 'react-native';

import { type Breakpoint, createStyles, useBreakpoint } from '@/theme';

export interface BentoCellProps {
  children: ReactNode;
  /** The whole width of a phone, half of a large tablet's. */
  wide?: boolean;
}

/** One card of a `BentoGrid`, and how much of a row it takes. */
export function BentoCell({ children }: BentoCellProps) {
  return <>{children}</>;
}

export interface BentoGridProps {
  /** `BentoCell`s, in order; empty slots (`false`, `null`) are skipped. */
  children: ReactNode;
  testID?: string;
}

/** Columns per window size (DESIGN_SYSTEM §5); a wide card takes two. */
export const BENTO_COLUMNS: Record<Breakpoint, number> = { phone: 2, tablet: 4, largeTablet: 4 };

type Cell = ReactElement<BentoCellProps>;
const spanOf = (cell: Cell) => (cell.props.wide ? 2 : 1);

/** Fills each row in turn, so the order follows the reading direction. */
function intoRows(cells: readonly Cell[], columns: number): Cell[][] {
  const rows: Cell[][] = [];
  let free = 0;
  for (const cell of cells) {
    if (spanOf(cell) > free) {
      rows.push([]);
      free = columns;
    }
    rows.at(-1)!.push(cell);
    free -= spanOf(cell);
  }
  return rows;
}

/**
 * Cards of two sizes in rows of equal height (DESIGN_SYSTEM §9). What is left of a row goes to its
 * cards, so there are no holes.
 */
export function BentoGrid({ children, testID }: BentoGridProps) {
  const styles = useStyles();
  const columns = BENTO_COLUMNS[useBreakpoint()];
  const cells = Children.toArray(children).filter((child): child is Cell => isValidElement(child));
  return (
    <View style={styles.grid} testID={testID}>
      {intoRows(cells, columns).map((row, index) => (
        <View key={row[0]?.key ?? index} style={styles.row}>
          {row.map((cell) => (
            <View key={cell.key} style={[styles.cell, spanOf(cell) === 2 && styles.wide]}>
              {cell}
            </View>
          ))}
        </View>
      ))}
    </View>
  );
}

// Half the gap on each side of a cell, so cards line up with the rows above, whatever their sizes.
const useStyles = createStyles(({ spacing }) => ({
  grid: { rowGap: spacing.md },
  row: { flexDirection: 'row', marginHorizontal: -spacing.md / 2 },
  cell: { flexGrow: 1, flexShrink: 1, flexBasis: 0, paddingHorizontal: spacing.md / 2 },
  wide: { flexGrow: 2 },
}));
