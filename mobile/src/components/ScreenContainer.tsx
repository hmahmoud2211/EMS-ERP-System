import { Stack } from 'expo-router';
import { type ReactNode, useCallback, useEffect, useRef } from 'react';
import {
  type HostInstance,
  KeyboardAvoidingView,
  Platform,
  ScrollView,
  type ScrollViewInstance,
  View,
} from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';

import { BringIntoViewContext } from '@/hooks/useBringIntoView';
import { createStyles, useTheme } from '@/theme';
import { bringIntoView } from '@/utils/bringIntoView';

import { ConnectionBanner } from './ConnectionBanner';

export interface ScreenContainerProps {
  children: ReactNode;
  /** Scrolls the content; forms and long details need it. */
  scroll?: boolean;
  /** A new value scrolls the content back to the top, such as a form's next step. */
  scrollKey?: string | number;
  /** Centers the content, for sign-in and for full-screen states. */
  centered?: boolean;
  /** A tab's screen: the tab bar already keeps clear of the bottom edge. */
  inTabs?: boolean;
  /** Stays under the content and above the keyboard, such as an `ActionBar`. */
  footer?: ReactNode;
  /**
   * A screen pushed above the tabs: its title in the stack's header, which has the back button
   * and keeps clear of the top edge. Translated.
   */
  title?: string;
}

const ALL_EDGES = ['top', 'bottom', 'left', 'right'] as const;
const TAB_EDGES = ['top', 'left', 'right'] as const;
const UNDER_HEADER_EDGES = ['bottom', 'left', 'right'] as const;

/**
 * The frame of every screen (DESIGN_SYSTEM §9): safe areas, background, gutter, keyboard, and
 * what the connection holds back.
 */
export function ScreenContainer({
  children,
  scroll = false,
  scrollKey,
  centered = false,
  inTabs = false,
  footer,
  title,
}: ScreenContainerProps) {
  const styles = useStyles();
  const scroller = useRef<ScrollViewInstance>(null);
  useEffect(() => scroller.current?.scrollTo({ y: 0, animated: false }), [scrollKey]);
  const { layout } = useTheme();
  const show = useCallback(
    (part: HostInstance) => {
      if (scroller.current) bringIntoView(scroller.current, part, layout.screenGutter);
    },
    [layout.screenGutter],
  );
  const content = centered ? [styles.content, styles.centered] : styles.content;
  return (
    <SafeAreaView
      style={[styles.safe, footer && title !== undefined ? styles.underFooter : null]}
      edges={title !== undefined ? UNDER_HEADER_EDGES : inTabs ? TAB_EDGES : ALL_EDGES}
    >
      {title !== undefined && <Stack.Screen options={{ title }} />}
      <KeyboardAvoidingView
        style={styles.page}
        behavior={Platform.OS === 'ios' ? 'padding' : undefined}
      >
        <ConnectionBanner />
        {scroll ? (
          <ScrollView
            ref={scroller}
            contentContainerStyle={content}
            keyboardShouldPersistTaps="handled"
          >
            <BringIntoViewContext value={show}>{children}</BringIntoViewContext>
          </ScrollView>
        ) : (
          <View style={[styles.fill, content]}>{children}</View>
        )}
        {footer}
      </KeyboardAvoidingView>
    </SafeAreaView>
  );
}

const useStyles = createStyles(({ colors, spacing, layout }) => ({
  safe: { flex: 1, backgroundColor: colors.background },
  // The footer's surface goes on to the bottom edge of the screen; a tab has its bar there.
  underFooter: { backgroundColor: colors.surface },
  page: { flex: 1, backgroundColor: colors.background },
  fill: { flex: 1 },
  content: { flexGrow: 1, padding: layout.screenGutter, gap: spacing.lg },
  centered: { justifyContent: 'center' },
}));
