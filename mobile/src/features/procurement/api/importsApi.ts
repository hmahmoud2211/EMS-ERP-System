import { fileImportApi, type Schema } from '@/api';

export type SupplierImportCheck = Schema<'SupplierImportCheck'>;

/** Importing suppliers and their contacts from a file already uploaded for it (Q-013, D-174). */
export const supplierImportsApi = fileImportApi<SupplierImportCheck>('/supplier-imports');
