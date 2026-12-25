import { fileImportApi, type Schema } from '@/api';

export type ProductImportCheck = Schema<'ProductImportCheck'>;

/** Importing products from a file already uploaded for it (Q-013, D-174). */
export const productImportsApi = fileImportApi<ProductImportCheck>('/product-imports');
