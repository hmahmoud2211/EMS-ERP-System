import { useWindowDimensions } from 'react-native';

import type { Breakpoint, LayoutTokens } from './types';
import { useTheme } from './useTheme';

export function breakpointFor(width: number, breakpoints: LayoutTokens['breakpoints']): Breakpoint {
  if (width >= breakpoints.largeTablet) return 'largeTablet';
  if (width >= breakpoints.tablet) return 'tablet';
  return 'phone';
}

/** The window's breakpoint. Layout code never compares widths itself (DESIGN_SYSTEM §5). */
export function useBreakpoint(): Breakpoint {
  const { width } = useWindowDimensions();
  return breakpointFor(width, useTheme().layout.breakpoints);
}
