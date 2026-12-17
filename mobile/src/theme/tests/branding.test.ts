import { applyBranding } from '../branding';
import { contrastRatio } from '../contrast';
import { darkTokens } from '../tokens/dark';
import { lightTokens } from '../tokens/light';

const light = lightTokens.colors;
const dark = darkTokens.colors;

describe('applyBranding', () => {
  it('keeps the defaults without branding', () => {
    expect(applyBranding(light, 'light', null)).toEqual({ colors: light, rejected: [] });
    const none = { primaryColor: null, secondaryColor: null };
    expect(applyBranding(dark, 'dark', none)).toEqual({ colors: dark, rejected: [] });
  });

  it('applies a readable brand primary with its text colour, focus ring, and muted tint', () => {
    const { colors, rejected } = applyBranding(light, 'light', {
      primaryColor: '#7A1F5C',
      secondaryColor: '#0B6E4F',
    });

    expect(rejected).toEqual([]);
    expect(colors.primary).toBe('#7A1F5C');
    expect(colors.focusRing).toBe('#7A1F5C');
    expect(colors.onPrimary).toBe('#FFFFFF');
    expect(colors.secondary).toBe('#0B6E4F');
    expect(contrastRatio(colors.textPrimary, colors.primaryMuted)).toBeGreaterThanOrEqual(4.5);
    expect(contrastRatio(colors.primary, colors.primaryMuted)).toBeGreaterThanOrEqual(4.5);
    // Branding never touches the other semantic colours.
    expect(colors.textPrimary).toBe(light.textPrimary);
    expect(colors.background).toBe(light.background);
  });

  it('falls back when a brand colour is too faint or malformed', () => {
    const { colors, rejected } = applyBranding(light, 'light', {
      primaryColor: '#F5E663',
      secondaryColor: 'teal',
    });

    expect(rejected).toEqual(['primary', 'secondary']);
    expect(colors).toEqual(light);
  });

  it('lightens the brand primary in dark mode until it reads on the dark surface', () => {
    const { colors, rejected } = applyBranding(dark, 'dark', {
      primaryColor: '#1E3A8A',
      secondaryColor: null,
    });

    expect(rejected).toEqual([]);
    expect(colors.primary).not.toBe('#1E3A8A');
    expect(contrastRatio(colors.primary, dark.surface)).toBeGreaterThanOrEqual(4.5);
    expect(contrastRatio(colors.onPrimary, colors.primary)).toBeGreaterThanOrEqual(4.5);
  });

  it('tints even a near-black brand until it reads, and drops a malformed one', () => {
    const tinted = applyBranding(dark, 'dark', { primaryColor: '#050505', secondaryColor: null });
    expect(tinted.rejected).toEqual([]);
    expect(contrastRatio(tinted.colors.primary, dark.surface)).toBeGreaterThanOrEqual(4.5);

    const malformed = applyBranding(dark, 'dark', { primaryColor: '#12', secondaryColor: null });
    expect(malformed).toEqual({ colors: dark, rejected: ['primary'] });
  });
});
