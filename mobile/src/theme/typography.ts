import type { TextStyle } from 'react-native';

import { FONT_FAMILIES, type FontWeight } from './fonts';
import type { Script, TypeStyle } from './types';

interface ScaleEntry {
  size: number;
  /** Line heights: Arabic needs roughly 15–20% more for its ascenders and diacritics. */
  lineHeight: Record<Script, number>;
  weight: FontWeight;
  /** Latin only: Arabic letters join, so spacing them out breaks the word. */
  tracking?: number;
  /** Digits of one width, so figures line up and don't jump as they change. */
  tabular?: boolean;
}

/** The type scale in pt (DESIGN_SYSTEM §4). */
export const TYPE_SCALE: Record<TypeStyle, ScaleEntry> = {
  metricLarge: {
    size: 36,
    lineHeight: { latin: 44, arabic: 52 },
    weight: 'bold',
    tracking: -1,
    tabular: true,
  },
  metric: {
    size: 26,
    lineHeight: { latin: 32, arabic: 38 },
    weight: 'bold',
    tracking: -0.6,
    tabular: true,
  },
  display: { size: 32, lineHeight: { latin: 40, arabic: 48 }, weight: 'bold', tracking: -0.8 },
  headline: { size: 26, lineHeight: { latin: 32, arabic: 40 }, weight: 'bold', tracking: -0.6 },
  title: { size: 20, lineHeight: { latin: 28, arabic: 32 }, weight: 'semibold', tracking: -0.4 },
  subtitle: {
    size: 17,
    lineHeight: { latin: 24, arabic: 28 },
    weight: 'semibold',
    tracking: -0.2,
  },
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
      ...(entry.tracking && script === 'latin' ? { letterSpacing: entry.tracking } : null),
      ...(entry.tabular ? { fontVariant: ['tabular-nums'] } : null),
    };
  }
  return styles;
}
