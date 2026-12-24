import type { AppIconName } from '@/components';

import type { ProductKind, Tracking } from '../api/catalogueApi';

export const PRODUCT_KINDS = ['equipment', 'spare_part', 'consumable', 'service'] as const;
export const TRACKINGS = ['none', 'lot', 'serial'] as const satisfies readonly Tracking[];

export const KIND_ICONS: Record<ProductKind, AppIconName> = {
  equipment: 'package-variant-closed',
  spare_part: 'puzzle-outline',
  consumable: 'cube-outline',
  service: 'account-wrench-outline',
};

/** A product as the API names it, where documents are attached to it (D-125). */
export const PRODUCT_RECORD = 'inventory.product';

/** How many specifications a product can have, and how finely a unit is counted, at most. */
export const MAX_SPECIFICATIONS = 50;
export const MAX_DECIMAL_PLACES = 4;
