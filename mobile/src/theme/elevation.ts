import type { ViewStyle } from 'react-native';

import { palette } from './primitives';
import type { ColorTokens, ElevationLevel, ThemeMode } from './types';

const SHADOWS: Record<
  ElevationLevel,
  [opacity: number, radius: number, offsetY: number, android: number]
> = {
  level0: [0, 0, 0, 0],
  level1: [0.05, 14, 4, 1],
  level2: [0.08, 20, 8, 3],
  level3: [0.12, 28, 12, 8],
  level4: [0.16, 36, 16, 12],
};

/**
 * Shadows in light mode. In dark mode shadows barely show, so a raised surface gets a border
 * instead, with `surfaceElevated` as its background (DESIGN_SYSTEM §5).
 */
export function elevationFor(
  mode: ThemeMode,
  colors: ColorTokens,
): Record<ElevationLevel, ViewStyle> {
  const levels = {} as Record<ElevationLevel, ViewStyle>;
  for (const [level, [opacity, blur, offsetY, android]] of Object.entries(SHADOWS) as [
    ElevationLevel,
    (typeof SHADOWS)[ElevationLevel],
  ][]) {
    levels[level] =
      mode === 'dark'
        ? level === 'level0'
          ? {}
          : { borderWidth: 1, borderColor: colors.border }
        : {
            shadowColor: palette.neutral900,
            shadowOpacity: opacity,
            shadowRadius: blur,
            shadowOffset: { width: 0, height: offsetY },
            elevation: android,
          };
  }
  return levels;
}
