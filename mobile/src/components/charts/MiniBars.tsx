import { View } from 'react-native';

import { createStyles } from '@/theme';

import { ChartColumn } from './ChartColumn';

export interface MiniBarsProps {
  /** In order; null for nothing known. */
  values: readonly (number | null)[];
}

/** The shape of a few figures on a `KPICard`, without axes (DESIGN_SYSTEM §9). Decorative: the
 * card says what they come to, and its screen has each. */
export function MiniBars({ values }: MiniBarsProps) {
  const styles = useStyles();
  const most = Math.max(...values.map((value) => value ?? 0), 0);
  return (
    <View
      style={styles.bars}
      accessibilityElementsHidden
      importantForAccessibility="no-hide-descendants"
    >
      {values.map((value, index) => (
        <View key={index} style={styles.band}>
          <ChartColumn share={value === null || most === 0 ? null : value / most} />
        </View>
      ))}
    </View>
  );
}

const useStyles = createStyles(({ spacing }) => ({
  bars: { direction: 'ltr', flexDirection: 'row', height: spacing.xxxl, gap: spacing.xxs },
  band: { flex: 1 },
}));
