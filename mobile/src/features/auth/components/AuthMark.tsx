import { LinearGradient } from 'expo-linear-gradient';

import { AppIcon, type AppIconName } from '@/components';
import { createStyles, useTheme } from '@/theme';

const FROM = { x: 0, y: 0 };
const TO = { x: 1, y: 1 };

/** The mark above a sign-in step, on the brand's gradient. Decorative: the heading says the same. */
export function AuthMark({ icon }: { icon: AppIconName }) {
  const styles = useStyles();
  const { hero } = useTheme();
  return (
    <LinearGradient colors={hero.colors} start={FROM} end={TO} style={styles.mark}>
      <AppIcon name={icon} size="xl" color={hero.text} />
    </LinearGradient>
  );
}

const useStyles = createStyles(({ hero, radius, layout, spacing, elevation }) => ({
  mark: {
    ...elevation.level3,
    width: layout.minTouchTarget + spacing.lg,
    height: layout.minTouchTarget + spacing.lg,
    alignItems: 'center',
    justifyContent: 'center',
    borderRadius: radius.lg,
    borderWidth: layout.borderWidth.thin,
    borderColor: hero.border,
  },
}));
