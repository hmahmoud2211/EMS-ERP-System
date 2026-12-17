import { useState } from 'react';
import { Pressable, View } from 'react-native';

import { createStyles } from '@/theme';
import { haptics } from '@/utils/haptics';

import { AppText } from '../AppText';
import { ChartColumn } from './ChartColumn';

export interface ChartBar {
  key: string;
  /** Under the bar, short: "Sun". Empty where there is no room for each. */
  label: string;
  /** Null for nothing known, which isn't drawn as zero. */
  value: number | null;
  /** The whole of it, formatted: "Sunday, 13 Dec: 7 h 45 min". Shown when pressed, and read out. */
  detail: string;
}

export interface BarChartProps {
  bars: readonly ChartBar[];
  /** Above the bars until one is pressed, such as what they are of: "Last 7 days". */
  caption: string;
}

/**
 * One series over time, such as the hours of each day (DESIGN_SYSTEM §9). Each bar can be pressed,
 * and read out, for its own figure. Time runs from left to right in Arabic too, as in reports.
 */
export function BarChart({ bars, caption }: BarChartProps) {
  const styles = useStyles();
  const [pressed, setPressed] = useState<string | null>(null);
  const most = Math.max(...bars.map(({ value }) => value ?? 0), 0);
  const chosen = bars.find(({ key }) => key === pressed);
  return (
    <View style={styles.chart}>
      <AppText variant="caption" tone={chosen ? 'primary' : 'secondary'} numberOfLines={1}>
        {chosen?.detail ?? caption}
      </AppText>
      <View style={styles.plot}>
        {bars.map(({ key, label, value, detail }) => (
          <Pressable
            key={key}
            onPress={() => {
              haptics.select();
              setPressed(key === pressed ? null : key);
            }}
            accessibilityRole="button"
            accessibilityLabel={detail}
            accessibilityState={{ selected: key === pressed }}
            style={styles.band}
          >
            <ChartColumn
              share={value === null || most === 0 ? null : value / most}
              faded={chosen !== undefined && key !== pressed}
            />
            <AppText variant="micro" tone="secondary" numberOfLines={1} maxFontSizeMultiplier={1}>
              {label}
            </AppText>
          </Pressable>
        ))}
      </View>
    </View>
  );
}

const useStyles = createStyles(({ spacing, layout }) => ({
  chart: { gap: spacing.sm },
  plot: { direction: 'ltr', flexDirection: 'row', height: layout.chartHeight, gap: spacing.xxs },
  band: { flex: 1, alignItems: 'center', gap: spacing.xs },
}));
