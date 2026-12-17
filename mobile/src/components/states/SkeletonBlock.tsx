import { View } from 'react-native';

import { createStyles } from '@/theme';

export interface SkeletonBlockProps {
  /** A line of text, a figure, an icon's square, or a card's inside. */
  shape?: 'line' | 'metric' | 'icon' | 'area';
  /** How much of the width it takes. */
  width?: 'full' | 'wide' | 'half' | 'short';
  /** On the overview card's gradient. */
  onHero?: boolean;
}

/** One grey shape of a `SkeletonLoader`. */
export function SkeletonBlock({ shape = 'line', width = 'full', onHero }: SkeletonBlockProps) {
  const styles = useStyles();
  return <View style={[styles.block, styles[width], styles[shape], onHero && styles.onHero]} />;
}

const useStyles = createStyles(({ colors, hero, radius, typography, spacing, layout }) => ({
  block: { borderRadius: radius.sm, backgroundColor: colors.surfaceMuted },
  onHero: { backgroundColor: hero.fill },
  full: { width: '100%' },
  wide: { width: '72%' },
  half: { width: '48%' },
  short: { width: '30%' },
  line: { height: typography.caption.fontSize },
  metric: { height: typography.metric.fontSize },
  icon: { width: spacing.xxxl + spacing.xs, height: spacing.xxxl + spacing.xs },
  area: { height: layout.rowHeight.twoLine },
}));
