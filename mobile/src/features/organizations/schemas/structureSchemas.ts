import type { TFunction } from 'i18next';
import { z } from 'zod';

import {
  codeField,
  emailField,
  optionalText,
  phoneField,
  requireOneName,
} from '@/validation/fields';

const COUNTRY = /^[A-Za-z]{2}$/;

/** A two-letter country code that may stay empty (`CountryCode`). */
export function optionalCountry(t: TFunction) {
  return z
    .string()
    .trim()
    .refine(
      (value) => value === '' || COUNTRY.test(value),
      t('organizations.organizations.countryInvalid'),
    );
}

/** The code and both names every structure record has (DATABASE_SCHEMA §3). */
function named(t: TFunction) {
  return {
    code: codeField(t),
    name_en: optionalText(t, 200),
    name_ar: optionalText(t, 200),
  };
}

/** `BranchCreate` and `BranchUpdate`. */
export function createBranchSchema(t: TFunction) {
  return z
    .object({
      ...named(t),
      address_line: optionalText(t, 300),
      city: optionalText(t, 100),
      region: optionalText(t, 100),
      country_code: optionalCountry(t),
      phone: phoneField(t),
      email: emailField(t, { required: false }),
      is_headquarters: z.boolean(),
    })
    .superRefine(requireOneName(t, 'name_en', 'name_ar'));
}

/** `DepartmentCreate` and `DepartmentUpdate`: placed in a branch, under a parent, or neither. */
export function createDepartmentSchema(t: TFunction) {
  return z
    .object({
      ...named(t),
      branch_id: z.string().nullable(),
      parent_id: z.string().nullable(),
      cost_center_id: z.string().nullable(),
    })
    .superRefine(requireOneName(t, 'name_en', 'name_ar'));
}

/** `CostCenterCreate` and `CostCenterUpdate`. */
export function createCostCenterSchema(t: TFunction) {
  return z
    .object({ ...named(t), parent_id: z.string().nullable() })
    .superRefine(requireOneName(t, 'name_en', 'name_ar'));
}

/** `TeamCreate` and `TeamUpdate`: a team always belongs to one department. */
export function createTeamSchema(t: TFunction) {
  return z
    .object({
      ...named(t),
      department_id: z
        .string()
        .nullable()
        .refine((id) => Boolean(id), t('validation.required')),
    })
    .superRefine(requireOneName(t, 'name_en', 'name_ar'));
}

/** `JobPositionCreate` and `JobPositionUpdate`: titles rather than names, and a grade. */
export function createPositionSchema(t: TFunction) {
  return z
    .object({
      code: codeField(t),
      title_en: optionalText(t, 200),
      title_ar: optionalText(t, 200),
      grade: optionalText(t, 20),
      department_id: z.string().nullable(),
    })
    .superRefine(requireOneName(t, 'title_en', 'title_ar'));
}

export type BranchValues = z.infer<ReturnType<typeof createBranchSchema>>;
export type DepartmentValues = z.infer<ReturnType<typeof createDepartmentSchema>>;
export type CostCenterValues = z.infer<ReturnType<typeof createCostCenterSchema>>;
export type TeamValues = z.infer<ReturnType<typeof createTeamSchema>>;
export type PositionValues = z.infer<ReturnType<typeof createPositionSchema>>;
