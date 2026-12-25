import type { Schema } from '@/api';

export type SupplierColumn = Schema<'SupplierColumn'>;

/** The file's purpose, as the API registers it for uploads. */
export const SUPPLIER_IMPORT = 'procurement.import';

/** A supplier's headings, in the order the app suggests: they go on its first row (D-174). */
export const SUPPLIER_COLUMNS = [
  'supplier_ref',
  'name_en',
  'name_ar',
  'categories',
  'tax_registration_no',
  'commercial_registration_no',
  'email',
  'phone',
  'website',
  'country',
  'city',
  'address',
  'currency',
  'payment_terms_days',
  'payment_terms_note',
  'lead_time_days',
  'notes',
  'allow_same_name',
] as const satisfies readonly SupplierColumn[];

/** Any of these in a row adds a contact; the first of each supplier is the primary one. */
export const CONTACT_COLUMNS = [
  'contact_name',
  'contact_job_title',
  'contact_email',
  'contact_phone',
  'contact_mobile',
] as const satisfies readonly SupplierColumn[];

export const REQUIRED_COLUMNS: readonly SupplierColumn[] = ['supplier_ref'];
