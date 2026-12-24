import { orNull, toWholeNumber } from '@/validation/fields';

import type { SupplierCategoryRead, SupplierRead, SupplierSummary } from '../api/suppliersApi';
import type {
  EvaluationValues,
  SupplierCategoryValues,
  SupplierValues,
} from '../schemas/supplierSchemas';

type Named = Pick<SupplierSummary, 'name_en' | 'name_ar'>;
/** A whole number as a field has it. */
export const numberText = (value: number | null) => (value === null ? '' : String(value));

export const EMPTY_SUPPLIER: SupplierValues = {
  name_en: '',
  name_ar: '',
  categories: [],
  phone: '',
  email: '',
  website: '',
  address: '',
  city: '',
  country_code: '',
  tax_registration_no: '',
  commercial_registration_no: '',
  currency_code: '',
  payment_terms_days: '',
  payment_terms_note: '',
  lead_time_days: '',
  notes: '',
};

/** `nameOf` reads a category's name in the interface language. */
export const toSupplierValues =
  (nameOf: (record: Named) => string) =>
  (supplier: SupplierRead): SupplierValues => ({
    name_en: supplier.name_en ?? '',
    name_ar: supplier.name_ar ?? '',
    categories: supplier.categories.map((category) => ({
      id: category.id,
      label: nameOf(category),
      description: category.code,
    })),
    phone: supplier.phone ?? '',
    email: supplier.email ?? '',
    website: supplier.website ?? '',
    address: supplier.address ?? '',
    city: supplier.city ?? '',
    country_code: supplier.country_code ?? '',
    tax_registration_no: supplier.tax_registration_no ?? '',
    commercial_registration_no: supplier.commercial_registration_no ?? '',
    currency_code: supplier.currency_code ?? '',
    payment_terms_days: numberText(supplier.payment_terms_days),
    payment_terms_note: supplier.payment_terms_note ?? '',
    lead_time_days: numberText(supplier.lead_time_days),
    notes: supplier.notes ?? '',
  });

export const toSupplierBody = ({ categories, ...values }: SupplierValues) => ({
  name_en: orNull(values.name_en),
  name_ar: orNull(values.name_ar),
  category_ids: categories.map(({ id }) => id),
  phone: orNull(values.phone),
  email: orNull(values.email),
  website: orNull(values.website),
  address: orNull(values.address),
  city: orNull(values.city),
  country_code: orNull(values.country_code)?.toUpperCase() ?? null,
  tax_registration_no: orNull(values.tax_registration_no),
  commercial_registration_no: orNull(values.commercial_registration_no),
  currency_code: orNull(values.currency_code),
  payment_terms_days: toWholeNumber(values.payment_terms_days),
  payment_terms_note: orNull(values.payment_terms_note),
  lead_time_days: toWholeNumber(values.lead_time_days),
  notes: orNull(values.notes),
});
export type SupplierBody = ReturnType<typeof toSupplierBody>;

export const EMPTY_SUPPLIER_CATEGORY: SupplierCategoryValues = {
  code: '',
  name_en: '',
  name_ar: '',
};
export const toSupplierCategoryValues = (
  category: SupplierCategoryRead,
): SupplierCategoryValues => ({
  code: category.code,
  name_en: category.name_en ?? '',
  name_ar: category.name_ar ?? '',
});
export const toSupplierCategoryBody = (values: SupplierCategoryValues) => ({
  code: values.code,
  name_en: orNull(values.name_en),
  name_ar: orNull(values.name_ar),
});

/** The form has checked that the scores and the day are there. */
export const toEvaluationBody = (values: EvaluationValues) => ({
  evaluated_on: values.evaluated_on ?? '',
  quality: Number(values.quality),
  delivery: Number(values.delivery),
  price: Number(values.price),
  service: Number(values.service),
  comment: orNull(values.comment),
});
