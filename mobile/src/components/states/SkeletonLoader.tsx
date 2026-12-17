import { LinearGradient } from 'expo-linear-gradient';
import { type ReactNode, useEffect } from 'react';
import { useTranslation } from 'react-i18next';
import { StyleSheet, useWindowDimensions, View } from 'react-native';
import Animated, {
  Easing,
  useAnimatedStyle,
  useSharedValue,
  withRepeat,
  withTiming,
} from 'react-native-reanimated';

import { useDelayed } from '@/hooks/useDelayed';
import { createStyles, useTheme } from '@/theme';

// Skeletons wait this long, so a quick answer never flashes one (DESIGN_SYSTEM §9).
const SKELETON_DELAY_MS = 300;
// One pass of the light over the shapes; a wait, not an answer to a touch, so slower than those.
const SWEEP_MS = 1_300;
const SIDEWAYS = { start: { x: 0, y: 0 }, end: { x: 1, y: 0 } };

export interface SkeletonLoaderProps {
  /** `SkeletonBlock`s in the shape of what is on its way. */
  children: ReactNode;
}

/**
 * The shapes of what is loading, with one band of light passing over all of them (Rule §19): one
 * animation, however many shapes. Still, with reduced motion. Read out as "Loading".
 */
export function SkeletonLoader({ children }: SkeletonLoaderProps) {
  const { t } = useTranslation();
  const visible = useDelayed(SKELETON_DELAY_MS);
  return (
    <View accessible accessibilityRole="progressbar" accessibilityLabel={t('app.loading')}>
      {visible && (
        <>
          {children}
          <Shimmer />
        </>
      )}
    </View>
  );
}

function Shimmer() {
  const { width } = useWindowDimensions();
  const { glass } = useTheme();
  const styles = useStyles();
  const pass = useSharedValue(-1);
  useEffect(() => {
    pass.set(withRepeat(withTiming(1, { duration: SWEEP_MS, easing: Easing.linear }), -1));
  }, [pass]);
  const moving = useAnimatedStyle(() => ({ transform: [{ translateX: pass.value * width }] }));
  return (
    <View style={[StyleSheet.absoluteFill, styles.clip]} pointerEvents="none">
      <Animated.View style={[StyleSheet.absoluteFill, moving]}>
        <LinearGradient
          colors={['transparent', glass.highlight[0], 'transparent']}
          style={StyleSheet.absoluteFill}
          {...SIDEWAYS}
        />
      </Animated.View>
    </View>
  );
}

const useStyles = createStyles(() => ({ clip: { overflow: 'hidden' } }));
