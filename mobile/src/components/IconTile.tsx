import { View } from 'react-native';

import { createStyles, type StatusTone, useTheme } from '@/theme';

import { AppIcon, type AppIconName } from './AppIcon';

export interface IconTileProps {
  icon: AppIconName;
  /** `brand` is the organization's colour; a tone says what kind of thing it is. */
  tone?: 'brand' | StatusTone;
  size?: 'md' | 'lg';
}

/** An icon on a soft tinted square, at the start of a row or a card. Decorative. */
export function IconTile({ icon, tone = 'brand', size = 'md' }: IconTileProps) {
  const styles = useStyles();
  const { colors, status } = useTheme();
  const [fg, bg] =
    tone === 'brand' ? [colors.primary, colors.primaryMuted] : [status[tone].fg, status[tone].bg];
  const tint = { backgroundColor: bg };
  return (
    <View style={[styles.tile, styles[size], tint]}>
      <AppIcon name={icon} size={size === 'lg' ? 'lg' : 'md'} color={fg} />
    </View>
  );
}

const useStyles = createStyles(({ layout, radius, spacing }) => ({
  tile: { alignItems: 'center', justifyContent: 'center' },
  md: {
    width: spacing.xxxl + spacing.xs,
    height: spacing.xxxl + spacing.xs,
    borderRadius: radius.sm + spacing.xxs,
  },
  lg: { width: layout.minTouchTarget, height: layout.minTouchTarget, borderRadius: radius.md },
}));
