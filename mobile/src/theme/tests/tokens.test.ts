import { createTheme, FONT_ASSETS } from '@/theme';

import { spacing } from '../spacing';
import { darkTokens } from '../tokens/dark';
import { lightTokens } from '../tokens/light';
import { typographyFor } from '../typography';

// A change to any token is deliberate: update the snapshot in the same change (DESIGN_SYSTEM §2).
describe('design tokens', () => {
  it('keeps the light and dark colours', () => {
    expect(lightTokens).toMatchSnapshot();
    expect(darkTokens).toMatchSnapshot();
  });

  it('keeps the type scale for both scripts', () => {
    expect(typographyFor('latin')).toMatchSnapshot();
    expect(typographyFor('arabic')).toMatchSnapshot();
  });

  it('keeps the spacing, radius, elevation, icon, motion, and layout scales', () => {
    const { theme } = createTheme({ mode: 'light', direction: 'ltr', script: 'latin' });
    const { radius, iconSize, motion, layout, elevation } = theme;
    expect({ spacing, radius, iconSize, motion, layout, elevation }).toMatchSnapshot();
    const dark = createTheme({ mode: 'dark', direction: 'ltr', script: 'latin' }).theme;
    expect(dark.elevation).toMatchSnapshot();
  });

  it('keeps the glass, the backdrop, and the overview card of both modes', () => {
    for (const mode of ['light', 'dark'] as const) {
      const { glass, backdrop, hero } = createTheme({
        mode,
        direction: 'ltr',
        script: 'latin',
      }).theme;
      expect({ glass, backdrop, hero }).toMatchSnapshot();
    }
  });

  it('uses only fonts the app loads', () => {
    for (const script of ['latin', 'arabic'] as const) {
      for (const style of Object.values(typographyFor(script))) {
        expect(Object.keys(FONT_ASSETS)).toContain(style.fontFamily);
      }
    }
  });

  it('gives Arabic taller lines than Latin', () => {
    const latin = typographyFor('latin');
    const arabic = typographyFor('arabic');
    for (const name of Object.keys(latin) as (keyof typeof latin)[]) {
      expect(arabic[name].lineHeight).toBeGreaterThan(latin[name].lineHeight ?? 0);
      expect(arabic[name].fontSize).toBe(latin[name].fontSize);
    }
  });
});
