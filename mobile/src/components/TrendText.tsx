import { View } from 'react-native';

import { createStyles } from '@/theme';

import { AppIcon } from './AppIcon';
import { AppText } from './AppText';

export interface TrendTextProps {
  /** Which way it went; it is not said whether that is good. */
  direction: 'up' | 'down' | 'flat';
  /** Translated and formatted, with what it is compared to: "12% more than the 7 days before". */
  label: string;
}

/** How a figure compares with the period before (DESIGN_SYSTEM §9). Only with data for both. */
export function TrendText({ direction, label }: TrendTextProps) {
  const styles = useStyles();
  return (
    <View style={styles.row}>
      {direction !== 'flat' && (
        <AppIcon name={direction === 'up' ? 'arrow-up' : 'arrow-down'} size="sm" />
      )}
      <AppText variant="caption" tone="secondary" style={styles.label}>
        {label}
      </AppText>
    </View>
  );
}

const useStyles = createStyles(({ spacing }) => ({
  row: { flexDirection: 'row', alignItems: 'center', gap: spacing.xxs },
  label: { flexShrink: 1 },
}));
