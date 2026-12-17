import { palette as p } from '../primitives';
import type { ModeTokens } from '../types';

/** The dark theme (DESIGN_SYSTEM §3.2–§3.5). Contrast is checked in `tests/contrast.test.ts`. */
export const darkTokens: ModeTokens = {
  colors: {
    background: p.ink950,
    surface: p.ink900,
    surfaceElevated: p.ink850,
    surfaceMuted: p.ink800,
    track: p.ink850,
    thumb: p.ink700,
    border: p.ink700,
    borderStrong: p.ink500,
    textPrimary: p.ink50,
    textSecondary: p.ink300,
    textDisabled: p.ink450,
    textInverse: p.ink950,
    primary: p.blue400,
    onPrimary: p.ink950,
    primaryMuted: p.blueDeep,
    secondary: p.indigo400,
    focusRing: p.blue400,
    overlay: p.scrimDark,
  },
  status: {
    neutral: { fg: p.ink300, bg: p.ink800, border: p.ink700, solid: p.ink500 },
    info: { fg: p.sky400, bg: p.skyDeep, border: p.skyDeep, solid: p.sky400 },
    success: { fg: p.emerald400, bg: p.emeraldDeep, border: p.emeraldDeep, solid: p.emerald400 },
    warning: { fg: p.amber400, bg: p.amberDeep, border: p.amberDeep, solid: p.amber400 },
    danger: { fg: p.red400, bg: p.redDeep, border: p.redDeep, solid: p.red400 },
    accent: { fg: p.indigo300, bg: p.indigoDeep, border: p.indigoDeep, solid: p.indigo400 },
  },
  chart: [p.blue500, p.teal500, p.amber600, p.violet500, p.pink500, p.lime600],
};
