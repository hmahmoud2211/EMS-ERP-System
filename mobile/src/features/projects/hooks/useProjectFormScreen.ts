import { useRecordForm } from '@/hooks/useRecordForm';

import { projectsApi } from '../api/projectsApi';
import { OVER } from '../constants/projectLooks';
import { createProjectSchema, type ProjectValues } from '../schemas/projectSchemas';
import {
  EMPTY_PROJECT,
  type ProjectBody,
  toProjectBody,
  toProjectValues,
} from '../utils/projectValues';
import { useProjectChoices } from './useProjectChoices';
import { AFTER_PROJECT_CHANGE, projects, UPDATE } from './useProjectQueries';

/** A project's details, until it is closed or cancelled (D-135). Its progress is no field: it
 * follows its finished tasks (D-138). */
export function useProjectFormScreen() {
  const { form, record, screen } = useRecordForm({
    param: 'projectId',
    permissions: { create: UPDATE, update: UPDATE },
    useRecord: projects.useOne,
    send: {
      create: () => Promise.reject(new Error('A project is started in its own form.')),
      update: (id: string, body: ProjectBody & { version: number }) => projectsApi.update(id, body),
    },
    refresh: AFTER_PROJECT_CHANGE,
    schema: createProjectSchema,
    empty: EMPTY_PROJECT,
    toValues: toProjectValues,
    toBody: toProjectBody,
    apiFields: Object.keys(EMPTY_PROJECT) as (keyof ProjectValues)[],
    titles: {
      create: 'projects.edit',
      update: 'projects.edit',
      created: 'records.done.saved',
      saved: 'records.done.saved',
    },
  });
  return {
    screen: {
      ...screen,
      allowed: screen.allowed && record?.can_update !== false,
      readOnly: record !== undefined && OVER.includes(record.status),
    },
    control: form.control,
    choices: useProjectChoices(UPDATE, record),
    number: record?.number ?? '',
  };
}
