import type { ColorSchemeName } from 'react-native';

import { applyBranding, type BrandColor, type Branding } from './branding';
import { elevationFor } from './elevation';
import { motion } from './motion';
import { iconSize, layout, radius, spacing } from './spacing';
import { darkTokens } from './tokens/dark';
import { lightTokens } from './tokens/light';
import type { Direction, Script, Theme, ThemeMode, ThemePreference } from './types';
import { typographyFor } from './typography';

export interface ThemeOptions {
  mode: ThemeMode;
  direction: Direction;
  script: Script;
  branding?: Branding | null;
}

/** The light or dark mode in effect: the user's choice, or the system's under `system`. */
export function resolveMode(
  preference: ThemePreference,
  system: ColorSchemeName | null | undefined,
): ThemeMode {
  if (preference !== 'system') return preference;
  return system === 'dark' ? 'dark' : 'light';
}

export function createTheme({ mode, direction, script, branding = null }: ThemeOptions): {
  theme: Theme;
  rejected: BrandColor[];
} {
  const tokens = mode === 'dark' ? darkTokens : lightTokens;
  const { colors, rejected } = applyBranding(tokens.colors, mode, branding);
  const theme: Theme = {
    mode,
    direction,
    script,
    colors,
    status: tokens.status,
    chart: tokens.chart,
    typography: typographyFor(script),
    spacing,
    radius,
    elevation: elevationFor(mode, colors),
    iconSize,
    motion,
    layout,
  };
  return { theme, rejected };
}
