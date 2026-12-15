import MaterialCommunityIcons from '@expo/vector-icons/MaterialCommunityIcons';

import type { AppIconName } from '@/components';

/**
 * The character an icon draws. Icons are hidden from screen readers, so tests find them with
 * `getByText(glyphOf(name), { includeHiddenElements: true })`.
 */
export function glyphOf(name: AppIconName): string {
  const glyph = MaterialCommunityIcons.getRawGlyphMap()[name];
  return typeof glyph === 'number' ? String.fromCodePoint(glyph) : glyph;
}
