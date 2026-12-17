import { LinearGradient } from 'expo-linear-gradient';
import { use } from 'react';
import { View } from 'react-native';
import { SafeAreaInsetsContext } from 'react-native-safe-area-context';

import { createStyles, useTheme } from '@/theme';

import { AppIcon, type AppIconName } from './AppIcon';
import { AppText } from './AppText';
import { PressableScale } from './PressableScale';

export interface FloatingActionButtonProps {
  /** Translated, and shown: "New user". */
  label: string;
  onPress: () => void;
  icon?: AppIconName;
}

const FROM = { x: 0, y: 0 };
const TO = { x: 1, y: 1 };

/**
 * The one thing to start from a list or a module's home, over its content at the end edge. It says
 * what it does: a plus alone means something else on every screen. Pass it as `ScreenContainer`'s
 * `floating`, which keeps the last row clear of it.
 */
export function FloatingActionButton({ label, onPress, icon = 'plus' }: FloatingActionButtonProps) {
  const styles = useStyles();
  const { hero, spacing } = useTheme();
  const bottom = use(SafeAreaInsetsContext)?.bottom ?? 0;
  const place = { bottom: Math.max(bottom, spacing.lg) };
  return (
    <View style={[styles.place, place]} pointerEvents="box-none">
      <PressableScale
        onPress={onPress}
        accessibilityRole="button"
        accessibilityLabel={label}
        style={styles.button}
      >
        <LinearGradient colors={hero.colors} start={FROM} end={TO} style={styles.pill}>
          <AppIcon name={icon} color={hero.text} />
          <AppText variant="label" numberOfLines={1} style={styles.label}>
            {label}
          </AppText>
        </LinearGradient>
      </PressableScale>
    </View>
  );
}

const useStyles = createStyles(({ hero, glass, spacing, radius, layout }) => ({
  place: {
    position: 'absolute',
    start: layout.screenGutter,
    end: layout.screenGutter,
    alignItems: 'flex-end',
  },
  button: { maxWidth: '100%', borderRadius: radius.pill, boxShadow: glass.shadow },
  pill: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: spacing.sm,
    minHeight: layout.fab,
    paddingStart: spacing.lg,
    paddingEnd: spacing.xl,
    borderRadius: radius.pill,
    borderWidth: layout.borderWidth.thin,
    borderColor: hero.border,
  },
  label: { flexShrink: 1, color: hero.text },
}));
