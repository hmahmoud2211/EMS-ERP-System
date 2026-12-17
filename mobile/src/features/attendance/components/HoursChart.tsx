import { useTranslation } from 'react-i18next';
import { View } from 'react-native';

import { AppText, BarChart, TrendText } from '@/components';
import { createStyles } from '@/theme';

import type { useWorkedHours } from '../hooks/useWorkedHours';

export interface HoursChartProps {
  hours: ReturnType<typeof useWorkedHours>;
}

/** The user's own hours of some days: what they come to, against the days before, and each. */
export function HoursChart({ hours }: HoursChartProps) {
  const { t } = useTranslation();
  const styles = useStyles();
  if (hours.empty) return <AppText tone="secondary">{t('attendance.hoursChart.none')}</AppText>;
  return (
    <View style={styles.chart}>
      <View style={styles.summary}>
        <AppText variant="metric">{hours.total}</AppText>
        {hours.trend && <TrendText {...hours.trend} />}
      </View>
      <BarChart bars={hours.bars} caption={hours.caption} />
    </View>
  );
}

const useStyles = createStyles(({ spacing }) => ({
  chart: { gap: spacing.md },
  summary: { gap: spacing.xxs },
}));
