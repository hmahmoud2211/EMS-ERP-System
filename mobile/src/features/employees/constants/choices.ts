import type { Schema } from '@/api';

// The API's fixed lists, in the order they are offered; each has its label in the translations.
export const GENDERS = ['female', 'male'] as const satisfies readonly Schema<'Gender'>[];
export const MARITAL_STATUSES = [
  'single',
  'married',
  'divorced',
  'widowed',
] as const satisfies readonly Schema<'MaritalStatus'>[];
export const RELATIONSHIPS = [
  'spouse',
  'parent',
  'child',
  'sibling',
  'relative',
  'friend',
  'other',
] as const satisfies readonly Schema<'Relationship'>[];
export const QUALIFICATION_LEVELS = [
  'secondary',
  'diploma',
  'bachelor',
  'master',
  'doctorate',
  'other',
] as const satisfies readonly Schema<'QualificationLevel'>[];
export const SKILL_KINDS = [
  'specialization',
  'skill',
] as const satisfies readonly Schema<'SkillKind'>[];
export const SKILL_LEVELS = [
  'basic',
  'intermediate',
  'advanced',
  'expert',
] as const satisfies readonly Schema<'SkillLevel'>[];
export const NUMBER_TYPES = [
  'iban',
  'local',
] as const satisfies readonly Schema<'AccountNumberType'>[];

/** What an upload is for (D-092): the papers of the HR record, and the employee's photo. */
export const PAPER = 'employees.paper';
export const PHOTO = 'employees.photo';
export const MAX_PAPERS = 10;
export const MAX_EMERGENCY_CONTACTS = 5;
