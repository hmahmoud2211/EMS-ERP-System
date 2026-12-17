import { View } from 'react-native';

import { createStyles } from '@/theme';

export interface SkeletonBlockProps {
  /** A line of text, a figure, an icon's square, or a card's inside. */
  shape?: 'line' | 'metric' | 'icon' | 'area';
  /** How much of the width it takes. */
  width?: 'full' | 'wide' | 'half' | 'short';
}

/** One grey shape of a `SkeletonLoader`. */
export function SkeletonBlock({ shape = 'line', width = 'full' }: SkeletonBlockProps) {
  const styles = useStyles();
  return <View style={[styles.block, styles[width], styles[shape]]} />;
}

const useStyles = createStyles(({ colors, radius, typography, spacing, layout }) => ({
  block: { borderRadius: radius.sm, backgroundColor: colors.surfaceMuted },
  full: { width: '100%' },
  wide: { width: '72%' },
  half: { width: '48%' },
  short: { width: '30%' },
  line: { height: typography.caption.fontSize },
  metric: { height: typography.metric.fontSize },
  icon: { width: spacing.xxxl + spacing.xs, height: spacing.xxxl + spacing.xs },
  area: { height: layout.rowHeight.twoLine },
}));
