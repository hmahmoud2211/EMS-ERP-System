import { normalDecimal } from '@/components';
import { plainDecimal } from '@/utils/decimals';
import { orNull } from '@/validation/fields';

import type { ProductRead, SpecificationRead, SpecificationWrite } from '../api/catalogueApi';
import type { ProductValues, SpecificationValues } from '../schemas/productSchema';

export const EMPTY_SPECIFICATION: SpecificationValues = {
  label_en: '',
  label_ar: '',
  kind: 'text',
  text: '',
  number: '',
  number_unit: '',
  yes_no: 'yes',
};

export const EMPTY_PRODUCT: ProductValues = {
  kind: 'equipment',
  name_en: '',
  name_ar: '',
  category_id: null,
  unit_id: null,
  tracking: 'none',
  manufacturer_id: null,
  brand: '',
  model_number: '',
  part_number: '',
  barcode: '',
  description: '',
  specifications: [],
};

const toSpecificationValues = (read: SpecificationRead): SpecificationValues => ({
  label_en: read.label_en ?? '',
  label_ar: read.label_ar ?? '',
  kind: read.number_value !== null ? 'number' : read.yes_no_value !== null ? 'yes_no' : 'text',
  text: read.text_value ?? '',
  number: read.number_value === null ? '' : plainDecimal(read.number_value),
  number_unit: read.number_unit ?? '',
  yes_no: read.yes_no_value === false ? 'no' : 'yes',
});

/** Only the value of its kind: what was typed for another before the kind changed stays behind. */
export function toSpecificationBody(values: SpecificationValues): SpecificationWrite {
  const labels = { label_en: orNull(values.label_en), label_ar: orNull(values.label_ar) };
  switch (values.kind) {
    case 'text':
      return { ...labels, text_value: values.text };
    case 'number':
      return {
        ...labels,
        number_value: normalDecimal(values.number),
        number_unit: orNull(values.number_unit),
      };
    case 'yes_no':
      return { ...labels, yes_no_value: values.yes_no === 'yes' };
  }
}

export const toProductValues = (product: ProductRead): ProductValues => ({
  kind: product.kind,
  name_en: product.name_en ?? '',
  name_ar: product.name_ar ?? '',
  category_id: product.category.id,
  unit_id: product.unit.id,
  tracking: product.tracking,
  manufacturer_id: product.manufacturer?.id ?? null,
  brand: product.brand ?? '',
  model_number: product.model_number ?? '',
  part_number: product.part_number ?? '',
  barcode: product.barcode ?? '',
  description: product.description ?? '',
  specifications: product.specifications.map(toSpecificationValues),
});

/** The form has checked that the category and the unit are chosen. */
export const toProductBody = (values: ProductValues) => ({
  kind: values.kind,
  name_en: orNull(values.name_en),
  name_ar: orNull(values.name_ar),
  category_id: values.category_id ?? '',
  unit_id: values.unit_id ?? '',
  // A service is never in stock, so there is nothing to tell apart.
  tracking: values.kind === 'service' ? ('none' as const) : values.tracking,
  manufacturer_id: values.manufacturer_id,
  brand: orNull(values.brand),
  model_number: orNull(values.model_number),
  part_number: orNull(values.part_number),
  barcode: orNull(values.barcode),
  description: orNull(values.description),
  specifications: values.specifications.map(toSpecificationBody),
});
