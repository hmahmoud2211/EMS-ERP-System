import type { Schema } from '@/api';

export type ProductColumn = Schema<'ProductColumn'>;

/** The file's purpose, as the API registers it for uploads. */
export const PRODUCT_IMPORT = 'inventory.import';

/** A product's headings, in the order the app suggests (D-174). */
export const PRODUCT_COLUMNS = [
  'kind',
  'name_en',
  'name_ar',
  'category',
  'unit',
  'manufacturer',
  'brand',
  'model_number',
  'part_number',
  'barcode',
  'tracking',
  'description',
] as const satisfies readonly ProductColumn[];

export const REQUIRED_COLUMNS: readonly ProductColumn[] = ['kind', 'category', 'unit'];
