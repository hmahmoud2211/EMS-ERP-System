import type { Schema } from '@/api';

export type CustomerColumn = Schema<'CustomerColumn'>;

/** The file's purpose, as the API registers it for uploads. */
export const CUSTOMER_IMPORT = 'crm.import';

/** A customer's headings, in the order the app suggests: they go on its first row (D-132). */
export const CUSTOMER_COLUMNS = [
  'customer_ref',
  'kind',
  'name_en',
  'name_ar',
  'segment',
  'tax_registration_no',
  'commercial_registration_no',
  'email',
  'phone',
  'website',
  'country',
  'city',
  'address',
  'currency',
  'notes',
  'allow_same_name',
] as const satisfies readonly CustomerColumn[];

/** Any of these in a row adds a contact; the first of each customer is the primary one. */
export const CONTACT_COLUMNS = [
  'contact_name',
  'contact_job_title',
  'contact_email',
  'contact_phone',
  'contact_mobile',
] as const satisfies readonly CustomerColumn[];

export const REQUIRED_COLUMNS: readonly CustomerColumn[] = ['customer_ref'];
