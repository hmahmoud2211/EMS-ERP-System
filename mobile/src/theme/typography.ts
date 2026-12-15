import type { TextStyle } from 'react-native';

import { FONT_FAMILIES, type FontWeight } from './fonts';
import type { Script, TypeStyle } from './types';

interface ScaleEntry {
  size: number;
  /** Line heights: Arabic needs roughly 15–20% more for its ascenders and diacritics. */
  lineHeight: Record<Script, number>;
  weight: FontWeight;
}

/** The type scale in pt (DESIGN_SYSTEM §4). */
export const TYPE_SCALE: Record<TypeStyle, ScaleEntry> = {
  display: { size: 32, lineHeight: { latin: 40, arabic: 48 }, weight: 'bold' },
  headline: { size: 24, lineHeight: { latin: 32, arabic: 38 }, weight: 'semibold' },
  title: { size: 20, lineHeight: { latin: 28, arabic: 32 }, weight: 'semibold' },
  subtitle: { size: 17, lineHeight: { latin: 24, arabic: 28 }, weight: 'semibold' },
  body: { size: 15, lineHeight: { latin: 22, arabic: 26 }, weight: 'regular' },
  bodyStrong: { size: 15, lineHeight: { latin: 22, arabic: 26 }, weight: 'semibold' },
  label: { size: 14, lineHeight: { latin: 20, arabic: 24 }, weight: 'medium' },
  caption: { size: 12, lineHeight: { latin: 16, arabic: 20 }, weight: 'regular' },
  micro: { size: 11, lineHeight: { latin: 16, arabic: 18 }, weight: 'semibold' },
};

export function typographyFor(script: Script): Record<TypeStyle, TextStyle> {
  const styles = {} as Record<TypeStyle, TextStyle>;
  for (const [name, entry] of Object.entries(TYPE_SCALE) as [TypeStyle, ScaleEntry][]) {
    styles[name] = {
      fontFamily: FONT_FAMILIES[script][entry.weight],
      fontSize: entry.size,
      lineHeight: entry.lineHeight[script],
    };
  }
  return styles;
}
