import { useEffect } from 'react';
import { useWindowDimensions } from 'react-native';
import { Gesture } from 'react-native-gesture-handler';
import {
  useAnimatedStyle,
  useReducedMotion,
  useSharedValue,
  withSpring,
  withTiming,
} from 'react-native-reanimated';
import { scheduleOnRN } from 'react-native-worklets';

import { useTheme } from '@/theme';

// Pulled this far down, or flicked this fast, the sheet goes; less, and it springs back.
const FAR = 110;
const FAST = 900;

/**
 * A sheet's movement (`BottomSheet`): it springs up as it opens, follows a finger that pulls it
 * down by its header, and calls `onClose` when that went far enough.
 */
export function useSheetDrag(visible: boolean, onClose: () => void) {
  const { height } = useWindowDimensions();
  const { motion } = useTheme();
  const still = useReducedMotion();
  const offset = useSharedValue(0);
  const { gentle } = motion.spring;
  const { fast } = motion.duration;
  useEffect(() => {
    if (!visible) return;
    offset.set(still ? 0 : height / 2);
    offset.set(withSpring(0, gentle));
  }, [visible, still, height, offset, gentle]);
  const drag = Gesture.Pan()
    .activeOffsetY(8)
    .onUpdate(({ translationY }) => {
      offset.set(Math.max(translationY, 0));
    })
    .onEnd(({ translationY, velocityY }) => {
      if (translationY < FAR && velocityY < FAST) {
        offset.set(withSpring(0, gentle));
        return;
      }
      offset.set(withTiming(height, { duration: fast }));
      scheduleOnRN(onClose);
    });
  const moving = useAnimatedStyle(() => ({ transform: [{ translateY: offset.value }] }));
  return { drag, moving };
}
