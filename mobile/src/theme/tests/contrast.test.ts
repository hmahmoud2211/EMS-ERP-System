import { alpha, contrastRatio, isHexColor, mix } from '../contrast';
import { createTheme } from '../createTheme';
import { darkTokens } from '../tokens/dark';
import { lightTokens } from '../tokens/light';
import type { ColorTokens, ModeTokens } from '../types';

describe('contrast arithmetic', () => {
  it('matches the WCAG reference values', () => {
    expect(contrastRatio('#000000', '#FFFFFF')).toBeCloseTo(21, 5);
    expect(contrastRatio('#FFFFFF', '#000000')).toBeCloseTo(21, 5);
    expect(contrastRatio('#777777', '#777777')).toBe(1);
    expect(contrastRatio('#777777', '#FFFFFF')).toBeCloseTo(4.48, 2);
  });

  it('mixes and validates colours', () => {
    expect(mix('#000000', '#FFFFFF', 0)).toBe('#000000');
    expect(mix('#000000', '#FFFFFF', 1)).toBe('#FFFFFF');
    expect(mix('#000000', '#FFFFFF', 0.5)).toBe('#808080');
    expect(isHexColor('#1E5AA8')).toBe(true);
    expect(alpha('#1E5AA8', 0.5)).toBe('rgba(30,90,168,0.5)');
    for (const bad of ['1E5AA8', '#1E5AA', '#1E5AA8FF', 'blue', null, 42]) {
      expect(isHexColor(bad)).toBe(false);
    }
  });
});

const TEXT = 4.5;
const UI = 3;
const SURFACES: (keyof ColorTokens)[] = [
  'background',
  'surface',
  'surfaceElevated',
  'surfaceMuted',
  'track',
  'thumb',
  'primaryMuted',
];

// Every pair DESIGN_SYSTEM §3 requires, checked against WCAG AA.
describe.each([
  ['light', lightTokens],
  ['dark', darkTokens],
] as [string, ModeTokens][])('the %s theme', (_, { colors, status }) => {
  it.each(SURFACES)('reads body text on %s', (surface) => {
    expect(contrastRatio(colors.textPrimary, colors[surface])).toBeGreaterThanOrEqual(TEXT);
    expect(contrastRatio(colors.textSecondary, colors[surface])).toBeGreaterThanOrEqual(TEXT);
  });

  it('reads the primary colour as text and behind its own text', () => {
    expect(contrastRatio(colors.onPrimary, colors.primary)).toBeGreaterThanOrEqual(TEXT);
    expect(contrastRatio(colors.primary, colors.surface)).toBeGreaterThanOrEqual(TEXT);
    expect(contrastRatio(colors.primary, colors.background)).toBeGreaterThanOrEqual(TEXT);
    expect(contrastRatio(colors.primary, colors.primaryMuted)).toBeGreaterThanOrEqual(TEXT);
  });

  it('shows input borders, the focus ring, and the secondary colour at 3:1', () => {
    for (const surface of ['background', 'surface', 'surfaceMuted'] as const) {
      expect(contrastRatio(colors.borderStrong, colors[surface])).toBeGreaterThanOrEqual(UI);
      expect(contrastRatio(colors.focusRing, colors[surface])).toBeGreaterThanOrEqual(UI);
    }
    expect(contrastRatio(colors.secondary, colors.surface)).toBeGreaterThanOrEqual(UI);
  });

  it.each(Object.keys(status))('reads the %s tone on its own background and on surface', (tone) => {
    const { fg, bg } = status[tone as keyof typeof status];
    expect(contrastRatio(fg, bg)).toBeGreaterThanOrEqual(TEXT);
    expect(contrastRatio(fg, colors.surface)).toBeGreaterThanOrEqual(TEXT);
  });
});

// What the redesign lays text on besides the surfaces: the backdrop and the overview card, with the
// default brand and with an organization's own (DESIGN_SYSTEM §11).
describe.each(['light', 'dark'] as const)('gradients in the %s theme', (mode) => {
  it.each([
    ['the default brand', null],
    ['a dark brand', { primaryColor: '#7A1F5C', secondaryColor: '#0B6E4F' }],
    ['a bright brand', { primaryColor: '#B45309', secondaryColor: '#DB2777' }],
  ])('reads text on the backdrop and the overview card with %s', (_, branding) => {
    const { theme } = createTheme({ mode, direction: 'ltr', script: 'latin', branding });
    const { colors, backdrop, hero } = theme;
    const stops = backdrop.match(/#[0-9a-f]{6}/gi) ?? [];
    expect(stops).toHaveLength(3);
    for (const stop of stops) {
      expect(contrastRatio(colors.textPrimary, stop)).toBeGreaterThanOrEqual(TEXT);
      expect(contrastRatio(colors.textSecondary, stop)).toBeGreaterThanOrEqual(TEXT);
      expect(contrastRatio(colors.primary, stop)).toBeGreaterThanOrEqual(UI);
    }
    for (const stop of hero.colors) {
      expect(contrastRatio(hero.text, stop)).toBeGreaterThanOrEqual(TEXT);
      expect(contrastRatio(hero.textMuted, stop)).toBeGreaterThanOrEqual(TEXT);
    }
  });
});
