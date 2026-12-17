import { palette as p } from '../primitives';
import type { ModeTokens } from '../types';

/** The light theme (DESIGN_SYSTEM §3.2–§3.5). Contrast is checked in `tests/contrast.test.ts`. */
export const lightTokens: ModeTokens = {
  colors: {
    background: p.neutral25,
    surface: p.neutral0,
    surfaceElevated: p.neutral0,
    surfaceMuted: p.neutral50,
    track: p.neutral100,
    thumb: p.neutral0,
    border: p.neutral100,
    borderStrong: p.neutral450,
    textPrimary: p.neutral900,
    textSecondary: p.neutral600,
    textDisabled: p.neutral400,
    textInverse: p.neutral0,
    primary: p.blue600,
    onPrimary: p.neutral0,
    primaryMuted: p.blue50,
    secondary: p.indigo500,
    focusRing: p.blue600,
    overlay: p.scrimLight,
  },
  status: {
    neutral: { fg: p.neutral700, bg: p.neutral50, border: p.neutral100, solid: p.neutral400 },
    info: { fg: p.sky700, bg: p.sky50, border: p.sky50, solid: p.sky500 },
    success: { fg: p.emerald700, bg: p.emerald50, border: p.emerald50, solid: p.emerald500 },
    warning: { fg: p.amber700, bg: p.amber50, border: p.amber50, solid: p.amber500 },
    danger: { fg: p.red700, bg: p.red50, border: p.red50, solid: p.red500 },
    accent: { fg: p.indigo600, bg: p.indigo50, border: p.indigo50, solid: p.indigo500 },
  },
  chart: [p.blue600, p.teal600, p.amber700, p.violet600, p.pink600, p.lime700],
};
