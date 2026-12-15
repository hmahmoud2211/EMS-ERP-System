import { palette as p } from '../primitives';
import type { ModeTokens } from '../types';

/** The light theme (DESIGN_SYSTEM §3.2–§3.5). Contrast is checked in `tests/contrast.test.ts`. */
export const lightTokens: ModeTokens = {
  colors: {
    background: p.neutral25,
    surface: p.neutral0,
    surfaceElevated: p.neutral0,
    surfaceMuted: p.neutral50,
    border: p.neutral100,
    borderStrong: p.neutral450,
    textPrimary: p.neutral900,
    textSecondary: p.neutral600,
    textDisabled: p.neutral400,
    textInverse: p.neutral0,
    primary: p.blue600,
    onPrimary: p.neutral0,
    primaryMuted: p.blue50,
    secondary: p.teal700,
    focusRing: p.blue600,
    overlay: p.scrimLight,
  },
  status: {
    neutral: { fg: p.neutral600, bg: p.neutral50, border: p.neutral600 },
    info: { fg: p.sky700, bg: p.sky50, border: p.sky700 },
    success: { fg: p.green700, bg: p.green50, border: p.green700 },
    warning: { fg: p.amber700, bg: p.amber50, border: p.amber700 },
    danger: { fg: p.red700, bg: p.red50, border: p.red700 },
    accent: { fg: p.teal700, bg: p.teal50, border: p.teal700 },
  },
  chart: [p.blue600, p.teal700, p.amber700, p.violet600, p.pink700, p.lime700],
};
