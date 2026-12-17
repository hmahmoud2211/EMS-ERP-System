import { HeaderHeightContext } from 'expo-router/react-navigation';
import { createContext, use } from 'react';
import { Platform } from 'react-native';
import { SafeAreaInsetsContext } from 'react-native-safe-area-context';

import { type Theme, useTheme } from '@/theme';

export interface ScreenInsets {
  top: number;
  bottom: number;
}

const NONE: ScreenInsets = { top: 0, bottom: 0 };

/**
 * On iOS the stack's header is glass that the content scrolls under. Android's can't blur, so it
 * is drawn in the backdrop's colour above the content.
 */
export const HEADER_OVER_CONTENT = Platform.OS === 'ios';

/** What a list that fills its screen leaves clear at its ends: the glass it scrolls under. */
export const ScreenInsetsContext = createContext<ScreenInsets>(NONE);

/** For a list's `contentContainerStyle`, so its first and last rows aren't left under glass. */
export const useScreenInsets = () => use(ScreenInsetsContext);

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
export function useScreenFrame({ titled, inTabs }: ScreenFrameOptions): ScreenInsets {
  const theme = useTheme();
  const safe = use(SafeAreaInsetsContext) ?? NONE;
  const header = use(HeaderHeightContext) ?? 0;
  return {
    top: !titled ? safe.top : HEADER_OVER_CONTENT ? header : 0,
    bottom: inTabs ? navBarSpace(safe.bottom, theme) : safe.bottom,
  };
}
