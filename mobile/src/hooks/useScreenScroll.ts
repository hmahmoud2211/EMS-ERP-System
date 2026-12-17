import { useCallback, useEffect, useRef } from 'react';
import type { HostInstance, ScrollViewInstance } from 'react-native';
import { useAnimatedScrollHandler, useSharedValue } from 'react-native-reanimated';

import { useTheme } from '@/theme';
import { bringIntoView } from '@/utils/bringIntoView';

/**
 * A scrolling screen's scroll view (`ScreenContainer`): back to the top when `key` changes, how far
 * it has scrolled, for what reacts to that, and how to show a part of it. `covered` is how much of
 * its top lies under glass.
 */
export function useScreenScroll(key: string | number | undefined, covered: number) {
  const scroller = useRef<ScrollViewInstance>(null);
  const scrolled = useSharedValue(0);
  const onScroll = useAnimatedScrollHandler((event) => {
    scrolled.value = event.contentOffset.y;
  });
  const { layout } = useTheme();
  const gap = covered + layout.screenGutter;
  useEffect(() => scroller.current?.scrollTo({ y: 0, animated: false }), [key]);
  const show = useCallback(
    (part: HostInstance) => {
      if (scroller.current) bringIntoView(scroller.current, part, gap, covered);
    },
    [gap, covered],
  );
  return { scroller, scrolled, onScroll, show };
}

export type ScreenScroll = ReturnType<typeof useScreenScroll>;
