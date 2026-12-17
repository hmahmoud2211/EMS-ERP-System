import { type ReactNode, useState } from 'react';
import { KeyboardAvoidingView, Platform, View } from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';

import { useConnectionNotice } from '@/hooks/useConnectionNotice';
import { useScreenFrame } from '@/hooks/useScreenFrame';
import { useScreenScroll } from '@/hooks/useScreenScroll';
import { createStyles, useTheme } from '@/theme';

import { ConnectionBanner } from './ConnectionBanner';
import { GlassHeader } from './GlassHeader';
import { ScreenBody } from './ScreenBody';
import { ScreenHeader } from './ScreenHeader';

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
  /** Over the content's end, which keeps clear of it: a `FloatingActionButton`. */
  floating?: ReactNode;
  /** A screen pushed above the tabs: its title, beside the way back (`ScreenHeader`). Translated. */
  title?: string;
  /** With `scroll`: the content starts with the title, as an `IdentityHeader`, so the header has it
   * only once that has scrolled away. */
  named?: boolean;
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
  floating,
  title,
  named = false,
}: ScreenContainerProps) {
  const styles = useStyles();
  const { layout } = useTheme();
  const notice = useConnectionNotice();
  const safeTop = useScreenFrame({ titled: false, inTabs }).top;
  const frame = useScreenFrame({ titled: title !== undefined, inTabs });
  const [headerHeight, setHeaderHeight] = useState(0);
  const top = Math.max(headerHeight, frame.top);
  // Content that scrolls starts under the glass; what stays still, and a notice, start below it.
  const under = (scroll || list) && !notice;
  const covered = under ? top : 0;
  const start = { paddingTop: under ? 0 : top };
  const clearance = floating ? layout.fab + layout.screenGutter : 0;
  const scrolling = useScreenScroll(scrollKey, covered);
  const { scrolled } = scrolling;
  const bar =
    title === undefined ? (
      header
    ) : (
      <ScreenHeader title={title} scrolled={named ? scrolled : undefined} />
    );
  return (
    <View style={styles.screen}>
      <SafeAreaView style={styles.fill} edges={SIDES}>
        <KeyboardAvoidingView
          style={[styles.fill, start]}
          behavior={Platform.OS === 'ios' ? 'padding' : undefined}
        >
          {notice && <ConnectionBanner notice={notice} />}
          <ScreenBody
            scroll={scroll}
            list={list}
            centered={centered}
            scrolling={scrolling}
            top={covered}
            bottom={footer ? 0 : frame.bottom + clearance}
            onRefresh={onRefresh}
          >
            {children}
          </ScreenBody>
          {footer}
        </KeyboardAvoidingView>
      </SafeAreaView>
      {floating}
      {bar && (
        <GlassHeader top={safeTop} scrolled={scrolled} onHeight={setHeaderHeight}>
          {bar}
        </GlassHeader>
      )}
    </View>
  );
}

const SIDES = ['left', 'right'] as const;

const useStyles = createStyles(({ colors, backdrop }) => ({
  screen: { flex: 1, backgroundColor: colors.background, backgroundImage: backdrop },
  fill: { flex: 1 },
}));
