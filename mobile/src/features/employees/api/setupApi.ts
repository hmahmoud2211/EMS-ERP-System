import { resourceApi, type Schema } from '@/api';

export type EmploymentTypeRead = Schema<'EmploymentTypeRead'>;
export type EmploymentTypeCreate = Schema<'EmploymentTypeCreate'>;
export type SkillRead = Schema<'SkillRead'>;
export type SkillCreate = Schema<'SkillCreate'>;
export type SkillKind = Schema<'SkillKind'>;

/** What the HR records choose from, by code: the kinds of contracts (D-100). */
export const employmentTypesApi = resourceApi<
  EmploymentTypeRead,
  EmploymentTypeRead,
  EmploymentTypeCreate,
  Schema<'EmploymentTypeUpdate'>
>('/employment-types', 'code');

/** The same: the skills and specializations (D-101). */
export const skillsApi = resourceApi<SkillRead, SkillRead, SkillCreate, Schema<'SkillUpdate'>>(
  '/skills',
  'code',
);
