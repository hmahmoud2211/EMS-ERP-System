import { alpha, contrastRatio, mix } from './contrast';
import { palette } from './primitives';
import type { ColorTokens, GlassTokens, HeroTokens, ThemeMode } from './types';

/**
 * Frosted glass (DESIGN_SYSTEM §11): what lies over the blur so that text on it stays readable, its
 * edge, and what stands in for it where the device can't blur or the user asked for less
 * transparency.
 */
export function glassFor(mode: ThemeMode, colors: ColorTokens): GlassTokens {
  const dark = mode === 'dark';
  return {
    fill: {
      subtle: alpha(colors.surface, dark ? 0.42 : 0.5),
      regular: alpha(colors.surface, dark ? 0.58 : 0.66),
      strong: alpha(colors.surface, dark ? 0.74 : 0.8),
    },
    solid: alpha(colors.surface, 0.97),
    selected: alpha(colors.primary, dark ? 0.2 : 0.12),
    border: dark ? alpha(palette.neutral0, 0.14) : alpha(palette.neutral0, 0.85),
    highlight: [
      alpha(palette.neutral0, dark ? 0.1 : 0.7),
      alpha(palette.neutral0, dark ? 0.02 : 0.08),
    ],
    blur: { subtle: 24, regular: 44, strong: 70 },
    // A CSS shadow isn't drawn under the surface itself, which would show through the glass.
    shadow: dark
      ? `0px 12px 32px ${alpha(palette.ink950, 0.7)}`
      : `0px 2px 6px ${alpha(palette.neutral900, 0.05)}, 0px 14px 34px ${alpha(palette.neutral900, 0.13)}`,
  };
}

/** The soft light behind every screen, as a `backgroundImage`: the brand's colours at the top, gone
 * by the middle. */
export function backdropFor(mode: ThemeMode, colors: ColorTokens): string {
  const faint = mode === 'dark' ? 0.87 : 0.92;
  const top = mix(colors.primary, colors.background, faint);
  const middle = mix(colors.secondary, colors.background, faint + 0.02);
  return `linear-gradient(165deg, ${top} 0%, ${middle} 22%, ${colors.background} 52%)`;
}

const ON_HERO = 5.5;
const INK_STEPS = [0, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7];

/** The colour, darkened until white text reads on it. */
function underWhite(color: string): string {
  for (const step of INK_STEPS) {
    const candidate = mix(color, palette.ink950, step);
    if (contrastRatio(palette.neutral0, candidate) >= ON_HERO) return candidate;
  }
  return mix(color, palette.ink950, 0.8);
}

/**
 * The gradient of the dashboard's overview card, from the light theme's brand colours in both
 * modes, so white text reads on it whatever the organization's branding is.
 */
export function heroFor(mode: ThemeMode, lightColors: ColorTokens): HeroTokens {
  const calm = mode === 'dark' ? 0.24 : 0;
  const from = mix(underWhite(lightColors.primary), palette.ink950, calm);
  const to = mix(underWhite(lightColors.secondary), palette.ink950, calm);
  return {
    colors: [from, to],
    text: palette.neutral0,
    textMuted: mix(palette.neutral0, from, 0.1),
    fill: alpha(palette.neutral0, 0.14),
    border: alpha(palette.neutral0, 0.2),
    track: alpha(palette.neutral0, 0.24),
  };
}
