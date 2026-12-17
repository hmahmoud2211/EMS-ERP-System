import { type ReactNode, useEffect } from 'react';
import { View } from 'react-native';
import Animated, { useAnimatedProps, useSharedValue, withTiming } from 'react-native-reanimated';
import Svg, { Circle } from 'react-native-svg';

import { createStyles, useTheme } from '@/theme';

const AnimatedCircle = Animated.createAnimatedComponent(Circle);
const FULL_TURN = 2 * Math.PI;

export interface ProgressRingProps {
  /** From 0 to 1; more is drawn as a whole turn. */
  share: number;
  /** Over the overview card's gradient, instead of on a surface. */
  onHero?: boolean;
  /** In the middle, such as the share in words. What is around it says what it is of. */
  children?: ReactNode;
}

/** How much of something is done, as a ring that fills from the top (DESIGN_SYSTEM §9).
 * Decorative: the text beside it, or in it, says the same. */
export function ProgressRing({ share, onHero = false, children }: ProgressRingProps) {
  const styles = useStyles();
  const { colors, hero, layout, motion } = useTheme();
  const { size, stroke } = layout.ring;
  const radius = (size - stroke) / 2;
  const length = FULL_TURN * radius;
  const filled = useSharedValue(0);
  const target = Math.min(Math.max(share, 0), 1);
  const { deliberate } = motion.duration;
  useEffect(() => {
    filled.set(withTiming(target, { duration: deliberate }));
  }, [filled, target, deliberate]);
  const drawn = useAnimatedProps(() => ({ strokeDashoffset: length * (1 - filled.value) }));
  const middle = size / 2;
  const circle = { cx: middle, cy: middle, r: radius, strokeWidth: stroke, fill: 'none' };
  return (
    <View
      style={styles.ring}
      accessibilityElementsHidden
      importantForAccessibility="no-hide-descendants"
    >
      <Svg width={size} height={size} style={styles.turned}>
        <Circle {...circle} stroke={onHero ? hero.track : colors.primaryMuted} />
        <AnimatedCircle
          {...circle}
          stroke={onHero ? hero.text : colors.primary}
          strokeLinecap="round"
          strokeDasharray={[length, length]}
          animatedProps={drawn}
          // Nothing done yet is no dot either, which a round cap would draw.
          opacity={target === 0 ? 0 : 1}
        />
      </Svg>
      {children}
    </View>
  );
}

const useStyles = createStyles(({ layout }) => ({
  ring: {
    width: layout.ring.size,
    height: layout.ring.size,
    alignItems: 'center',
    justifyContent: 'center',
  },
  // A circle's line starts at three o'clock.
  turned: { position: 'absolute', transform: [{ rotate: '-90deg' }] },
}));
