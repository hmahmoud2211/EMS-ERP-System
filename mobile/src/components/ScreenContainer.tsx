import { Stack } from 'expo-router';
import { type ReactNode, useState } from 'react';
import { KeyboardAvoidingView, Platform, View } from 'react-native';
import Animated from 'react-native-reanimated';
import { SafeAreaView } from 'react-native-safe-area-context';

import { BringIntoViewContext } from '@/hooks/useBringIntoView';
import { useConnectionNotice } from '@/hooks/useConnectionNotice';
import { NO_INSETS, ScreenInsetsContext, useScreenFrame } from '@/hooks/useScreenFrame';
import { useScreenScroll } from '@/hooks/useScreenScroll';
import { createStyles, useTheme } from '@/theme';

import { ConnectionBanner } from './ConnectionBanner';
import { GlassHeader } from './GlassHeader';
import { PullToRefresh } from './PullToRefresh';
import { ScreenBackdrop } from './ScreenBackdrop';

export interface ScreenContainerProps {
  children: ReactNode;
  /** Scrolls the content; forms and long details need it. */
  scroll?: boolean;
  /** A new value scrolls the content back to the top, such as a form's next step. */
  scrollKey?: string | number;
  /** With `scroll`: pulling down asks for everything on the screen again. */
  onRefresh?: () => Promise<unknown>;
  /** The content is one `DataList`, which scrolls under the glass by itself. */
  list?: boolean;
  /** Centers the content, for sign-in and for full-screen states. */
  centered?: boolean;
  /** A tab's screen: its content ends above the floating navigation. */
  inTabs?: boolean;
  /** A tab's own header, such as `TabHeader`: it stays, and turns to glass over the content. */
  header?: ReactNode;
  /** Stays under the content and above the keyboard, such as an `ActionBar`. */
  footer?: ReactNode;
  /**
   * A screen pushed above the tabs: its title in the stack's header, which has the back button
   * and keeps clear of the top edge. Translated.
   */
  title?: string;
}

/**
 * The frame of every screen (DESIGN_SYSTEM §9, §11): the backdrop, safe areas, gutter, keyboard,
 * what the connection holds back, and the room that the header and the navigation float over.
 */
export function ScreenContainer({
  children,
  scroll = false,
  scrollKey,
  onRefresh,
  list = false,
  centered = false,
  inTabs = false,
  header,
  footer,
  title,
}: ScreenContainerProps) {
  const styles = useStyles();
  const { layout } = useTheme();
  const notice = useConnectionNotice();
  const frame = useScreenFrame({ titled: title !== undefined, inTabs });
  const [headerHeight, setHeaderHeight] = useState(0);
  const top = header ? Math.max(headerHeight, frame.top) : frame.top;
  // Content that scrolls starts under the glass; what stays still, and a notice, start below it.
  const under = (scroll || list) && !notice;
  const inset = under ? top : 0;
  const bottom = footer ? 0 : frame.bottom;
  const { scroller, scrolled, onScroll, show } = useScreenScroll(scrollKey, inset);
  const start = { paddingTop: under ? 0 : top };
  const ends = { paddingTop: styles.content.padding + inset };
  const scrolling = [styles.content, centered && styles.centered, ends];
  const clear = { paddingBottom: styles.content.padding + bottom };
  // Content that scrolls by itself already ends clear of the glass.
  const side = layout.screenGutter;
  const reach = scroll ? { ...NO_INSETS, side } : { top: list ? ends.paddingTop : 0, bottom, side };
  return (
    <View style={styles.screen}>
      <ScreenBackdrop />
      {title !== undefined && <Stack.Screen options={{ title }} />}
      <SafeAreaView style={styles.fill} edges={SIDES}>
        <KeyboardAvoidingView
          style={[styles.fill, start]}
          behavior={Platform.OS === 'ios' ? 'padding' : undefined}
        >
          {notice && <ConnectionBanner notice={notice} />}
          {scroll ? (
            <Animated.ScrollView
              ref={scroller}
              onScroll={onScroll}
              contentContainerStyle={[scrolling, clear]}
              scrollIndicatorInsets={{ top: inset, bottom }}
              keyboardShouldPersistTaps="handled"
              refreshControl={onRefresh && <PullToRefresh onRefresh={onRefresh} top={inset} />}
            >
              <BringIntoViewContext value={show}>
                <ScreenInsetsContext value={reach}>{children}</ScreenInsetsContext>
              </BringIntoViewContext>
            </Animated.ScrollView>
          ) : (
            <ScreenInsetsContext value={reach}>
              <View
                style={[
                  styles.fill,
                  styles.still,
                  list && styles.list,
                  centered && styles.centered,
                ]}
              >
                {children}
              </View>
            </ScreenInsetsContext>
          )}
          {footer}
        </KeyboardAvoidingView>
      </SafeAreaView>
      {header && (
        <GlassHeader top={frame.top} scrolled={scrolled} onHeight={setHeaderHeight}>
          {header}
        </GlassHeader>
      )}
    </View>
  );
}

const SIDES = ['left', 'right'] as const;

const useStyles = createStyles(({ colors, spacing, layout }) => ({
  screen: { flex: 1, backgroundColor: colors.background },
  fill: { flex: 1 },
  content: { flexGrow: 1, padding: layout.screenGutter, gap: spacing.lg },
  still: {
    paddingHorizontal: layout.screenGutter,
    paddingTop: layout.screenGutter,
    gap: spacing.lg,
  },
  list: { paddingTop: 0 },
  centered: { justifyContent: 'center' },
}));
