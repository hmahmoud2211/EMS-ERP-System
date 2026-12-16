import type { TFunction } from 'i18next';
import { z } from 'zod';

import { requiredChoice, requiredOneOf, requireOrder } from '@/validation/choices';
import { optionalText, requiredText, wholeNumber } from '@/validation/fields';
import { uploadedFiles } from '@/validation/uploads';

import { QUALIFICATION_LEVELS, SKILL_LEVELS } from '../constants/choices';

/** `QualificationCreate` and `QualificationUpdate`. */
export function createQualificationSchema(t: TFunction) {
  return z.object({
    level: requiredOneOf(t, QUALIFICATION_LEVELS),
    title: requiredText(t, 200),
    institution: optionalText(t, 200),
    completed_year: wholeNumber(t, 1950, 2100, { optional: true }),
    file_ids: uploadedFiles(t),
  });
}
export type QualificationValues = z.infer<ReturnType<typeof createQualificationSchema>>;

/** `CertificationCreate` and `CertificationUpdate`. */
export function createCertificationSchema(t: TFunction) {
  const fields = z.object({
    name: requiredText(t, 200),
    issuer: optionalText(t, 200),
    credential_number: optionalText(t, 50),
    issued_on: z.string().nullable(),
    expires_on: z.string().nullable(),
    remind_days_before: wholeNumber(t, 0, 365),
    file_ids: uploadedFiles(t),
  });
  return fields.superRefine(requireOrder(t, 'issued_on', ['expires_on']));
}
export type CertificationValues = z.infer<ReturnType<typeof createCertificationSchema>>;

/** `ExperienceCreate` and `ExperienceUpdate`. */
export function createExperienceSchema(t: TFunction) {
  const fields = z.object({
    employer: requiredText(t, 200),
    job_title: requiredText(t, 200),
    starts_on: requiredChoice(t),
    ends_on: z.string().nullable(),
    summary: optionalText(t, 1000),
  });
  return fields.superRefine(requireOrder(t, 'starts_on', ['ends_on']));
}
export type ExperienceValues = z.infer<ReturnType<typeof createExperienceSchema>>;

/** `EmployeeSkillCreate` and `EmployeeSkillUpdate`; `''`: no level given. */
export function createEmployeeSkillSchema(t: TFunction) {
  return z.object({ skill_id: requiredChoice(t), level: z.enum(['', ...SKILL_LEVELS]) });
}
export type EmployeeSkillValues = z.infer<ReturnType<typeof createEmployeeSkillSchema>>;
