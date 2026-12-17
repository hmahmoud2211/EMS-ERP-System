import { createContext, use } from 'react';
import type { ScrollHandlerProcessed } from 'react-native-reanimated';
import { SafeAreaInsetsContext } from 'react-native-safe-area-context';

import { type Theme, useTheme } from '@/theme';

interface Ends {
  top: number;
  bottom: number;
}

export interface ScreenInsets extends Ends {
  /** The gutter, which a list or a row of chips scrolls through to the screen's edge. */
  side: number;
  /** What a list tells the header as it scrolls, so that it turns to glass. */
  onScroll?: ScrollHandlerProcessed<Record<string, unknown>>;
}

/** Off a screen's own content, such as in a sheet. */
export const NO_INSETS: ScreenInsets = { top: 0, bottom: 0, side: 0 };

/** What a list that fills its screen leaves clear: the glass it scrolls under, and the gutter. */
export const ScreenInsetsContext = createContext<ScreenInsets>(NO_INSETS);
export const useScreenInsets = () => use(ScreenInsetsContext);

/** For a list that fills its screen: it reaches the edges, its first and last rows aren't left
 * under glass, and no card is cut off at the gutter. */
export function useListFrame() {
  const { top, bottom, side, onScroll } = useScreenInsets();
  const { spacing } = useTheme();
  return {
    style: { marginHorizontal: -side },
    content: { paddingTop: top, paddingBottom: bottom + spacing.xxl, paddingHorizontal: side },
    top,
    indicator: { top, bottom },
    onScroll,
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
  /** Under a `ScreenHeader`. */
  titled: boolean;
  /** Over the floating navigation. */
  inTabs: boolean;
}

/** How high a header is before it is measured: its buttons and the space around them. */
const headerSpace = ({ layout, spacing }: Theme) => layout.minTouchTarget + spacing.sm * 2;

/** What a screen's content keeps clear of: the status bar and the header, and the bottom edge. */
export function useScreenFrame({ titled, inTabs }: ScreenFrameOptions): Ends {
  const theme = useTheme();
  const safe = use(SafeAreaInsetsContext) ?? NO_INSETS;
  return {
    top: safe.top + (titled ? headerSpace(theme) : 0),
    bottom: inTabs ? navBarSpace(safe.bottom, theme) : safe.bottom,
  };
}
