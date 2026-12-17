import { useEffect, useState } from 'react';
import type { LayoutChangeEvent } from 'react-native';
import { useAnimatedStyle, useSharedValue, withSpring } from 'react-native-reanimated';

import { useTheme } from '@/theme';

/**
 * The mark behind the chosen one of several equal parts in a row (`AppTabs`, `GlassBottomNav`),
 * which slides to another in the reading direction. `gap` is the space between the parts, and
 * `index` is -1 while none is chosen.
 */
export function useSlidingPill(index: number, count: number, gap: number) {
  const { direction, motion } = useTheme();
  const [width, setWidth] = useState(0);
  const part = count > 0 ? (width - gap * (count - 1)) / count : 0;
  const sign = direction === 'rtl' ? -1 : 1;
  const target = Math.max(index, 0) * (part + gap) * sign;
  const x = useSharedValue(target);
  const { snappy } = motion.spring;
  const placed = width > 0;
  useEffect(() => {
    x.set(placed ? withSpring(target, snappy) : target);
  }, [placed, target, snappy, x]);
  const sliding = useAnimatedStyle(() => ({
    width: part,
    opacity: index < 0 || !placed ? 0 : 1,
    transform: [{ translateX: x.value }],
  }));
  const onLayout = (event: LayoutChangeEvent) => setWidth(event.nativeEvent.layout.width);
  return { sliding, onLayout };
}
