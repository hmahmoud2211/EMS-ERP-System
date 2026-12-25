import { fileImportApi, type Schema } from '@/api';

export type CustomerImportCheck = Schema<'CustomerImportCheck'>;

/** Importing customers and their contacts from a file already uploaded for it (Q-013, D-132). */
export const customerImportsApi = fileImportApi<CustomerImportCheck>('/customer-imports');
