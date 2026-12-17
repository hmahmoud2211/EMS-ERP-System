import { useEffect } from 'react';
import { View } from 'react-native';
import Animated, { useAnimatedStyle, useSharedValue, withTiming } from 'react-native-reanimated';

import { createStyles, useTheme } from '@/theme';

export interface ChartColumnProps {
  /** Its height, from 0 to 1 of the room there is; null for nothing known. */
  share: number | null;
  /** Another one is chosen. */
  faded?: boolean;
}

/** One column of a `BarChart`, or of a `MiniBars`, that grows from the baseline. */
export function ChartColumn({ share, faded = false }: ChartColumnProps) {
  const styles = useStyles();
  const { motion } = useTheme();
  const { slow } = motion.duration;
  const grown = useSharedValue(0);
  useEffect(() => {
    grown.set(withTiming(1, { duration: slow }));
  }, [grown, slow]);
  const growing = useAnimatedStyle(() => ({ transform: [{ scaleY: grown.value }] }));
  const height = { height: `${Math.round((share ?? 0) * 100)}%` } as const;
  return (
    <View style={styles.room}>
      {share === null || share === 0 ? (
        <View style={styles.nothing} />
      ) : (
        <Animated.View style={[styles.column, faded && styles.faded, height, growing]} />
      )}
    </View>
  );
}

const useStyles = createStyles(({ chart, colors, spacing, layout }) => ({
  room: { flex: 1, width: '100%', alignItems: 'center', justifyContent: 'flex-end' },
  column: {
    width: '70%',
    maxWidth: spacing.xl,
    minHeight: spacing.xs,
    borderTopStartRadius: spacing.xs,
    borderTopEndRadius: spacing.xs,
    backgroundColor: chart[0],
    transformOrigin: 'bottom',
  },
  faded: { opacity: layout.opacity.disabled },
  // On the baseline, so a day with nothing has its place.
  nothing: {
    width: '70%',
    maxWidth: spacing.xl,
    height: spacing.xxs,
    borderRadius: spacing.xxs,
    backgroundColor: colors.borderStrong,
  },
}));
