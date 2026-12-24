import type { TFunction } from 'i18next';
import { z } from 'zod';

import { countryField, websiteField } from '@/validation/codes';
import { codeField, optionalText, requireOneName } from '@/validation/fields';

const named = (t: TFunction) => ({
  code: codeField(t),
  name_en: optionalText(t, 200),
  name_ar: optionalText(t, 200),
});

/** `ProductCategoryCreate` and `ProductCategoryUpdate`. */
export function createCategorySchema(t: TFunction) {
  return z
    .object({ ...named(t), parent_id: z.string().nullable() })
    .superRefine(requireOneName(t, 'name_en', 'name_ar'));
}
export type CategoryValues = z.infer<ReturnType<typeof createCategorySchema>>;

/** `ManufacturerCreate` and `ManufacturerUpdate`. */
export function createManufacturerSchema(t: TFunction) {
  return z
    .object({
      ...named(t),
      country_code: countryField(t, { required: false }),
      website: websiteField(t),
    })
    .superRefine(requireOneName(t, 'name_en', 'name_ar'));
}
export type ManufacturerValues = z.infer<ReturnType<typeof createManufacturerSchema>>;

/** `UnitCreate` and `UnitUpdate`; how finely it is counted is chosen once. */
export function createUnitSchema(t: TFunction) {
  return z
    .object({ ...named(t), decimal_places: z.string() })
    .superRefine(requireOneName(t, 'name_en', 'name_ar'));
}
export type UnitValues = z.infer<ReturnType<typeof createUnitSchema>>;
