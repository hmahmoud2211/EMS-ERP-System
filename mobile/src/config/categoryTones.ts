import type { IconTileProps } from '@/components/IconTile';

import type { NavigationCategory } from './modules';

/** Each category's colour, so a module is found by its place and not only by its name. */
export const CATEGORY_TONES: Record<NavigationCategory, NonNullable<IconTileProps['tone']>> = {
  people: 'info',
  commercial: 'warning',
  projects: 'accent',
  operations: 'warning',
  finance: 'success',
  insights: 'accent',
  self_service: 'accent',
  workspace: 'brand',
  administration: 'neutral',
};
