import type { TFunction } from 'i18next';
import { z } from 'zod';

import { requiredChoice } from '@/validation/choices';
import { countryField } from '@/validation/codes';
import {
  codeField,
  emailField,
  optionalText,
  phoneField,
  requireOneName,
  wholeNumber,
} from '@/validation/fields';

import { readCoordinates } from '../utils/coordinates';

// Metres around a place of work: closer than a phone can tell, or farther than a site.
const RADIUS = [20, 5000] as const;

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
      country_code: countryField(t, { required: false }),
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

/**
 * `BusinessLocationCreate` and `BusinessLocationUpdate`. The place on the map and how far around
 * it counts go together: a location without them isn't compared with check-ins.
 */
export function createBusinessLocationSchema(t: TFunction) {
  return z
    .object({
      ...named(t),
      branch_id: z.string().nullable(),
      address_line: optionalText(t, 300),
      coordinates: z
        .string()
        .refine(
          (text) => text.trim() === '' || readCoordinates(text) !== null,
          t('organizations.businessLocations.coordinatesWrong'),
        ),
      radius_meters: wholeNumber(t, ...RADIUS, { optional: true }),
    })
    .superRefine(requireOneName(t, 'name_en', 'name_ar'))
    .superRefine(({ coordinates, radius_meters: radius }, context) => {
      const [placed, reaches] = [coordinates.trim() !== '', radius.trim() !== ''];
      if (placed === reaches) return;
      const path = [placed ? 'radius_meters' : 'coordinates'];
      context.addIssue({ code: 'custom', path, message: t('validation.required') });
    });
}

/** `TeamCreate` and `TeamUpdate`: a team always belongs to one department. */
export function createTeamSchema(t: TFunction) {
  return z
    .object({
      ...named(t),
      department_id: requiredChoice(t),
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
export type BusinessLocationValues = z.infer<ReturnType<typeof createBusinessLocationSchema>>;
export type CostCenterValues = z.infer<ReturnType<typeof createCostCenterSchema>>;
export type TeamValues = z.infer<ReturnType<typeof createTeamSchema>>;
export type PositionValues = z.infer<ReturnType<typeof createPositionSchema>>;
