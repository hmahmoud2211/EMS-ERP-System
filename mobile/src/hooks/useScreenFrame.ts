import { HeaderHeightContext } from 'expo-router/react-navigation';
import { createContext, use } from 'react';
import { Platform } from 'react-native';
import { SafeAreaInsetsContext } from 'react-native-safe-area-context';

import { type Theme, useTheme } from '@/theme';

interface Ends {
  top: number;
  bottom: number;
}

export interface ScreenInsets extends Ends {
  /** The gutter, which a list or a row of chips scrolls through to the screen's edge. */
  side: number;
}

/** Off a screen's own content, such as in a sheet. */
export const NO_INSETS: ScreenInsets = { top: 0, bottom: 0, side: 0 };

/**
 * On iOS the stack's header is glass that the content scrolls under. Android's can't blur, so it
 * is drawn in the backdrop's colour above the content.
 */
export const HEADER_OVER_CONTENT = Platform.OS === 'ios';

/** What a list that fills its screen leaves clear: the glass it scrolls under, and the gutter. */
export const ScreenInsetsContext = createContext<ScreenInsets>(NO_INSETS);
export const useScreenInsets = () => use(ScreenInsetsContext);

/** For a list that fills its screen: it reaches the edges, its first and last rows aren't left
 * under glass, and no card is cut off at the gutter. */
export function useListFrame() {
  const { top, bottom, side } = useScreenInsets();
  const { spacing } = useTheme();
  return {
    style: { marginHorizontal: -side },
    content: { paddingTop: top, paddingBottom: bottom + spacing.xxl, paddingHorizontal: side },
    top,
    indicator: { top, bottom },
  };
}

/** How much of the bottom edge the floating navigation takes, its own gap above it included. */
export function navBarSpace(safeBottom: number, { layout, spacing }: Theme): number {
  return layout.navBar.height + navBarOffset(safeBottom, { layout }) + spacing.lg;
}

/** How far above the edge it floats: on the home indicator's level, or at its margin. */
export function navBarOffset(safeBottom: number, { layout }: Pick<Theme, 'layout'>): number {
  return Math.max(safeBottom, layout.navBar.margin);
}

export interface ScreenFrameOptions {
  /** Under the stack's header. */
  titled: boolean;
  /** Over the floating navigation. */
  inTabs: boolean;
}

/** What a screen's content keeps clear of: the status bar or the header, and the bottom edge. */
export function useScreenFrame({ titled, inTabs }: ScreenFrameOptions): Ends {
  const theme = useTheme();
  const safe = use(SafeAreaInsetsContext) ?? NO_INSETS;
  const header = use(HeaderHeightContext) ?? 0;
  return {
    top: !titled ? safe.top : HEADER_OVER_CONTENT ? header : 0,
    bottom: inTabs ? navBarSpace(safe.bottom, theme) : safe.bottom,
  };
}
