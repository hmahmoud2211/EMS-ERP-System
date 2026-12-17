import { View } from 'react-native';

import { createStyles } from '@/theme';

export interface MeterBarProps {
  /** From 0 to 1. */
  share: number;
}

/** A ratio against its limit, such as the leave that is left (DESIGN_SYSTEM §9). Decorative: the
 * figure beside it says the same. */
export function MeterBar({ share }: MeterBarProps) {
  const styles = useStyles();
  const filled = { width: `${Math.round(Math.min(Math.max(share, 0), 1) * 100)}%` } as const;
  return (
    <View style={styles.track}>
      <View style={[styles.fill, filled]} />
    </View>
  );
}

const useStyles = createStyles(({ colors, spacing, radius }) => ({
  track: {
    flexDirection: 'row',
    height: spacing.sm,
    overflow: 'hidden',
    borderRadius: radius.pill,
    backgroundColor: colors.primaryMuted,
  },
  fill: { borderRadius: radius.pill, backgroundColor: colors.primary },
}));
