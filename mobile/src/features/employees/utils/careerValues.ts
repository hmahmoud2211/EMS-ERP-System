import { uploadedIds } from '@/utils/uploads';
import { orNull, toWholeNumber } from '@/validation/fields';

import type {
  CertificationCreate,
  CertificationRead,
  EmployeeSkillCreate,
  EmployeeSkillRead,
  ExperienceCreate,
  ExperienceRead,
  QualificationCreate,
  QualificationRead,
} from '../api/profileApi';
import type {
  CertificationValues,
  EmployeeSkillValues,
  ExperienceValues,
  QualificationValues,
} from '../schemas/careerSchemas';
import { DEFAULT_REMINDER } from './contractValues';
import { storedPapers } from './papers';

export const EMPTY_QUALIFICATION: QualificationValues = {
  level: null,
  title: '',
  institution: '',
  completed_year: '',
  file_ids: [],
};

export function toQualificationValues(qualification: QualificationRead): QualificationValues {
  return {
    level: qualification.level,
    title: qualification.title,
    institution: qualification.institution ?? '',
    completed_year: qualification.completed_year?.toString() ?? '',
    file_ids: storedPapers(qualification.files),
  };
}

export function toQualificationBody(values: QualificationValues): QualificationCreate {
  return {
    level: values.level ?? 'other', // The schema has checked it.
    title: values.title,
    institution: orNull(values.institution),
    completed_year: toWholeNumber(values.completed_year),
    file_ids: uploadedIds(values.file_ids),
  };
}

export const EMPTY_CERTIFICATION: CertificationValues = {
  name: '',
  issuer: '',
  credential_number: '',
  issued_on: null,
  expires_on: null,
  remind_days_before: DEFAULT_REMINDER,
  file_ids: [],
};

export function toCertificationValues(certification: CertificationRead): CertificationValues {
  return {
    name: certification.name,
    issuer: certification.issuer ?? '',
    credential_number: certification.credential_number ?? '',
    issued_on: certification.issued_on,
    expires_on: certification.expires_on,
    remind_days_before: certification.remind_days_before.toString(),
    file_ids: storedPapers(certification.files),
  };
}

export function toCertificationBody(values: CertificationValues): CertificationCreate {
  return {
    ...values,
    issuer: orNull(values.issuer),
    credential_number: orNull(values.credential_number),
    remind_days_before: toWholeNumber(values.remind_days_before) ?? 0,
    file_ids: uploadedIds(values.file_ids),
  };
}

export const EMPTY_EXPERIENCE: ExperienceValues = {
  employer: '',
  job_title: '',
  starts_on: null,
  ends_on: null,
  summary: '',
};

export function toExperienceValues(experience: ExperienceRead): ExperienceValues {
  const { employer, job_title, starts_on, ends_on, summary } = experience;
  return { employer, job_title, starts_on, ends_on, summary: summary ?? '' };
}

export function toExperienceBody(values: ExperienceValues): ExperienceCreate {
  // The schema has checked the first day.
  return { ...values, starts_on: values.starts_on ?? '', summary: orNull(values.summary) };
}

export const EMPTY_EMPLOYEE_SKILL: EmployeeSkillValues = { skill_id: null, level: '' };

export function toEmployeeSkillValues({ skill, level }: EmployeeSkillRead): EmployeeSkillValues {
  return { skill_id: skill.id, level: level ?? '' };
}

export function toEmployeeSkillBody({ skill_id, level }: EmployeeSkillValues): EmployeeSkillCreate {
  return { skill_id: skill_id ?? '', level: level || null }; // The schema has checked the skill.
}
