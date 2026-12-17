import type { AppIconName } from '@/components';

import type { ServiceCategory } from '../api/servicesApi';

/** The kinds of services, in the order they are shown. */
export const CATEGORIES = [
  'documents',
  'equipment',
  'it_support',
  'other',
] as const satisfies readonly ServiceCategory[];

export const CATEGORY_ICONS = {
  documents: 'file-document-outline',
  equipment: 'briefcase-outline',
  it_support: 'monitor',
  other: 'help-circle-outline',
} as const satisfies Record<ServiceCategory, AppIconName>;
