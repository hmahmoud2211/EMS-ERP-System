import { contrastRatio, isHexColor, mix } from './contrast';
import { palette } from './primitives';
import type { ColorTokens, ThemeMode } from './types';

/** The organization's colours from the bootstrap (`#RRGGBB`, or null for the default). */
export interface Branding {
  primaryColor: string | null;
  secondaryColor: string | null;
}

export type BrandColor = 'primary' | 'secondary';

const TEXT_CONTRAST = 4.5;
const UI_CONTRAST = 3;
// Dark mode lightens a brand colour in these steps until it reads on the dark surface.
const TINT_STEPS = [0, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6];
// How far the brand colour fades into its muted tint, until it reads on it as a button's label.
const MUTED_STEPS = { light: [0.88, 0.92, 0.95, 0.98], dark: [0.7, 0.78, 0.86, 0.94] } as const;
const LIGHT_INK = palette.neutral0;
const DARK_INK = palette.ink950;

function readable(color: string, base: ColorTokens, min: number): boolean {
  return contrastRatio(color, base.surface) >= min && contrastRatio(color, base.background) >= min;
}

/** The brand colour, or for dark mode its first tint that reaches `min`; null if none does. */
function usable(color: string, mode: ThemeMode, base: ColorTokens, min: number): string | null {
  const steps = mode === 'dark' ? TINT_STEPS : [0];
  for (const step of steps) {
    const candidate = mix(color, LIGHT_INK, step);
    if (readable(candidate, base, min)) return candidate;
  }
  return null;
}

/** Black or white, whichever reads better on `color`. */
function inkOn(color: string): string {
  return contrastRatio(LIGHT_INK, color) >= contrastRatio(DARK_INK, color) ? LIGHT_INK : DARK_INK;
}

function primaryColors(color: string, mode: ThemeMode, base: ColorTokens): Partial<ColorTokens> {
  const primary = usable(color, mode, base, TEXT_CONTRAST);
  if (primary === null) return {};
  const onPrimary = inkOn(primary);
  if (contrastRatio(onPrimary, primary) < TEXT_CONTRAST) return {};
  const primaryMuted =
    MUTED_STEPS[mode]
      .map((step) => mix(primary, base.surface, step))
      .find(
        (muted) =>
          contrastRatio(base.textPrimary, muted) >= TEXT_CONTRAST &&
          contrastRatio(primary, muted) >= TEXT_CONTRAST,
      ) ?? base.surface;
  return { primary, onPrimary, focusRing: primary, primaryMuted };
}

/**
 * The theme's colours with the organization's brand applied (DESIGN_SYSTEM §6). A brand colour
 * that is malformed or doesn't reach its contrast target is dropped, and the default stays.
 * Branding never changes status tones, the other semantic colours, typography, or spacing.
 */
export function applyBranding(
  base: ColorTokens,
  mode: ThemeMode,
  branding: Branding | null,
): { colors: ColorTokens; rejected: BrandColor[] } {
  const colors = { ...base };
  const rejected: BrandColor[] = [];
  const primary = branding?.primaryColor ?? null;
  if (primary !== null) {
    const applied = isHexColor(primary) ? primaryColors(primary, mode, base) : {};
    if (applied.primary) Object.assign(colors, applied);
    else rejected.push('primary');
  }
  const secondary = branding?.secondaryColor ?? null;
  if (secondary !== null) {
    const applied = isHexColor(secondary) ? usable(secondary, mode, base, UI_CONTRAST) : null;
    if (applied) colors.secondary = applied;
    else rejected.push('secondary');
  }
  return { colors, rejected };
}
