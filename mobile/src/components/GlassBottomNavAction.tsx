import { LinearGradient } from 'expo-linear-gradient';
import { View } from 'react-native';
import Animated, { useAnimatedStyle, withSpring } from 'react-native-reanimated';

import { createStyles, useTheme } from '@/theme';

import { AppIcon } from './AppIcon';
import { PressableScale } from './PressableScale';

export interface NavAction {
  /** Translated: "Quick actions". */
  label: string;
  open: boolean;
  onPress: () => void;
}

const FROM = { x: 0, y: 0 };
const TO = { x: 1, y: 1 };

/** The button in the middle of `GlassBottomNav`, whose plus turns into a cross while its sheet is
 * open. */
export function GlassBottomNavAction({ action }: { action: NavAction }) {
  const styles = useStyles();
  const { hero, motion } = useTheme();
  const { open } = action;
  const { snappy } = motion.spring;
  const turning = useAnimatedStyle(
    () => ({ transform: [{ rotate: withSpring(open ? '45deg' : '0deg', snappy) }] }),
    [open, snappy],
  );
  return (
    <View style={styles.slot}>
      <PressableScale
        onPress={action.onPress}
        accessibilityRole="button"
        accessibilityLabel={action.label}
        accessibilityState={{ expanded: open }}
        style={styles.button}
      >
        <LinearGradient colors={hero.colors} start={FROM} end={TO} style={styles.disc}>
          <Animated.View style={turning}>
            <AppIcon name="plus" size="lg" color={hero.text} />
          </Animated.View>
        </LinearGradient>
      </PressableScale>
    </View>
  );
}

const useStyles = createStyles(({ hero, radius, layout, elevation }) => ({
  slot: { flex: 1, alignItems: 'center', justifyContent: 'center' },
  button: { borderRadius: radius.pill, ...elevation.level2, borderWidth: 0 },
  disc: {
    width: layout.navBar.action,
    height: layout.navBar.action,
    alignItems: 'center',
    justifyContent: 'center',
    borderRadius: radius.pill,
    borderWidth: layout.borderWidth.thin,
    borderColor: hero.border,
  },
}));
