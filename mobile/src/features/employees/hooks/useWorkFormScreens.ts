import { useLocalizedName } from '@/localization';

import { type EmployeeSkillCreate, employeeSkillsApi, experiencesApi } from '../api/profileApi';
import { createEmployeeSkillSchema, createExperienceSchema } from '../schemas/careerSchemas';
import {
  EMPTY_EMPLOYEE_SKILL,
  EMPTY_EXPERIENCE,
  toEmployeeSkillBody,
  toEmployeeSkillValues,
  toExperienceBody,
  toExperienceValues,
} from '../utils/careerValues';
import { useEmployeeTab } from './useEmployeeTab';
import { usePartForm } from './usePartForm';
import { afterProfileChange, careerQuery } from './useProfileQueries';
import { useSkillSource } from './useSetupQueries';

const MANAGE = 'employees.update';

/** Where an employee worked before (`employees.update`). */
export function useExperienceFormScreen() {
  const { employeeId, back } = useEmployeeTab('career');
  const api = experiencesApi(employeeId);
  return usePartForm({
    param: 'experienceId',
    permission: MANAGE,
    query: careerQuery(employeeId),
    parts: ({ experiences }) => experiences,
    send: api,
    remove: api.remove,
    refresh: afterProfileChange(employeeId),
    schema: createExperienceSchema,
    empty: EMPTY_EXPERIENCE,
    toValues: toExperienceValues,
    toBody: toExperienceBody,
    titles: { create: 'employees.experiences.new', update: 'employees.experiences.edit' },
    nameOf: ({ job_title }) => job_title,
    deleteMessage: 'employees.parts.deleteMessage',
    back,
  });
}

/** An employee's skill from the organization's list (`employees.update`): which one is chosen
 * once, and its level may change. */
export function useEmployeeSkillFormScreen() {
  const name = useLocalizedName();
  const { employeeId, back } = useEmployeeTab('career');
  const api = employeeSkillsApi(employeeId);
  const form = usePartForm({
    param: 'employeeSkillId',
    permission: MANAGE,
    query: careerQuery(employeeId),
    parts: ({ skills }) => skills,
    send: {
      create: api.create,
      update: (id, { level, version }: EmployeeSkillCreate & { version: number }) =>
        api.update(id, { level, version }),
    },
    remove: api.remove,
    refresh: afterProfileChange(employeeId),
    schema: createEmployeeSkillSchema,
    empty: EMPTY_EMPLOYEE_SKILL,
    toValues: toEmployeeSkillValues,
    toBody: toEmployeeSkillBody,
    titles: { create: 'employees.skills.new', update: 'employees.skills.edit' },
    nameOf: ({ skill }) => name(skill.name_en, skill.name_ar),
    deleteMessage: 'employees.parts.deleteMessage',
    back,
  });
  const skill = form.record?.skill;
  return {
    ...form,
    skills: useSkillSource(),
    skillLabel: skill ? name(skill.name_en, skill.name_ar) : null,
  };
}
