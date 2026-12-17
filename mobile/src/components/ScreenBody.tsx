import type { ReactNode } from 'react';
import { View } from 'react-native';
import Animated from 'react-native-reanimated';

import { BringIntoViewContext } from '@/hooks/useBringIntoView';
import { NO_INSETS, ScreenInsetsContext } from '@/hooks/useScreenFrame';
import type { ScreenScroll } from '@/hooks/useScreenScroll';
import { createStyles, useTheme } from '@/theme';

import { PullToRefresh } from './PullToRefresh';

export interface ScreenBodyProps {
  children: ReactNode;
  /** It scrolls here; with `list`, its one list does. */
  scroll: boolean;
  list: boolean;
  centered: boolean;
  scrolling: ScreenScroll;
  /** What floats over its top and its end, which the content starts and ends clear of. */
  top: number;
  bottom: number;
  onRefresh?: () => Promise<unknown>;
}

/** What is between a screen's header and its footer (`ScreenContainer`), scrolling or still. */
export function ScreenBody({
  children,
  scroll,
  list,
  centered,
  scrolling,
  top,
  bottom,
  onRefresh,
}: ScreenBodyProps) {
  const styles = useStyles();
  const { layout } = useTheme();
  const { scroller, onScroll, show } = scrolling;
  const side = layout.screenGutter;
  if (scroll) {
    const ends = { paddingTop: side + top, paddingBottom: side + bottom };
    // Content that scrolls here already ends clear of what floats.
    const reach = { ...NO_INSETS, side };
    return (
      <Animated.ScrollView
        ref={scroller}
        onScroll={onScroll}
        contentContainerStyle={[styles.content, centered && styles.centered, ends]}
        scrollIndicatorInsets={{ top, bottom }}
        keyboardShouldPersistTaps="handled"
        refreshControl={onRefresh && <PullToRefresh onRefresh={onRefresh} top={top} />}
      >
        <BringIntoViewContext value={show}>
          <ScreenInsetsContext value={reach}>{children}</ScreenInsetsContext>
        </BringIntoViewContext>
      </Animated.ScrollView>
    );
  }
  return (
    <ScreenInsetsContext value={{ top: list ? side + top : 0, bottom, side, onScroll }}>
      <View style={[styles.still, list && styles.list, centered && styles.centered]}>
        {children}
      </View>
    </ScreenInsetsContext>
  );
}

const useStyles = createStyles(({ spacing, layout }) => ({
  content: { flexGrow: 1, paddingHorizontal: layout.screenGutter, gap: spacing.lg },
  still: {
    flex: 1,
    paddingHorizontal: layout.screenGutter,
    paddingTop: layout.screenGutter,
    gap: spacing.lg,
  },
  list: { paddingTop: 0 },
  centered: { justifyContent: 'center' },
}));
