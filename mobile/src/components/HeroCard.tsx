import { LinearGradient } from 'expo-linear-gradient';
import type { ReactNode } from 'react';

import { createStyles, useTheme } from '@/theme';

export interface HeroCardProps {
  /** Drawn in `theme.hero`'s colours: white text, and translucent white behind figures. */
  children: ReactNode;
}

const FROM = { x: 0, y: 0 };
const TO = { x: 1, y: 1 };

/** The one card of a screen that stands out, on the brand's gradient (DESIGN_SYSTEM §9): Home's
 * overview, and who is signed in on Profile. Never more than one on a screen. */
export function HeroCard({ children }: HeroCardProps) {
  const styles = useStyles();
  const { hero } = useTheme();
  return (
    <LinearGradient colors={hero.colors} start={FROM} end={TO} style={styles.card}>
      {children}
    </LinearGradient>
  );
}

const useStyles = createStyles(({ hero, spacing, radius, layout, elevation }) => ({
  card: {
    ...elevation.level3,
    gap: spacing.lg,
    padding: spacing.xl,
    borderRadius: radius.xl,
    borderWidth: layout.borderWidth.thin,
    borderColor: hero.border,
  },
}));
