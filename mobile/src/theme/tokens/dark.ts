import { palette as p } from '../primitives';
import type { ModeTokens } from '../types';

/** The dark theme (DESIGN_SYSTEM §3.2–§3.5). Contrast is checked in `tests/contrast.test.ts`. */
export const darkTokens: ModeTokens = {
  colors: {
    background: p.ink950,
    surface: p.ink900,
    surfaceElevated: p.ink850,
    surfaceMuted: p.ink800,
    border: p.ink700,
    borderStrong: p.ink500,
    textPrimary: p.ink100,
    textSecondary: p.ink300,
    textDisabled: p.ink450,
    textInverse: p.ink950,
    primary: p.blue300,
    onPrimary: p.ink950,
    primaryMuted: p.navy700,
    secondary: p.teal300,
    focusRing: p.blue300,
    overlay: p.scrimDark,
  },
  status: {
    neutral: { fg: p.ink300, bg: p.ink800, border: p.ink300 },
    info: { fg: p.sky300, bg: p.skyDeep, border: p.sky300 },
    success: { fg: p.green300, bg: p.greenDeep, border: p.green300 },
    warning: { fg: p.amber300, bg: p.amberDeep, border: p.amber300 },
    danger: { fg: p.red300, bg: p.redDeep, border: p.red300 },
    accent: { fg: p.teal300, bg: p.tealDeep, border: p.teal300 },
  },
  chart: [p.blue300, p.teal300, p.amber300, p.violet300, p.pink300, p.lime300],
};
