import { router, useLocalSearchParams } from 'expo-router';
import { useMemo } from 'react';
import { useTranslation } from 'react-i18next';

import { ROUTES } from '@/config/routes';
import { useRecordForm } from '@/hooks/useRecordForm';
import { goBack } from '@/navigation/goBack';

import { type TaskListItem, type TaskRead, tasksApi } from '../api/planApi';
import { OVER, PRIORITIES } from '../constants/projectLooks';
import { FINISHED } from '../constants/taskLooks';
import { createTaskSchema, type TaskValues } from '../schemas/planSchemas';
import { EMPTY_TASK, type TaskBody, toTaskBody, toTaskValues } from '../utils/planValues';
import { AFTER_TASK_CHANGE, PLAN, tasks, usePartsQuery } from './usePlanQueries';
import { projects, useMembersQuery } from './useProjectQueries';
import { useProjectText } from './useProjectText';
import { useTaskText } from './useTaskText';

const FIELDS = Object.keys(EMPTY_TASK) as (keyof TaskValues)[];

/** A task of a project (D-136), or a subtask of the one the route names (`parentId`): who does it,
 * when, and what it waits for. */
export function useTaskFormScreen() {
  const { t } = useTranslation();
  const text = useProjectText();
  const words = useTaskText();
  const params = useLocalSearchParams<{ projectId?: string; parentId?: string }>();
  const { form, record, editing, screen } = useRecordForm({
    param: 'taskId',
    permissions: { create: PLAN, update: PLAN },
    useRecord: tasks.useOne,
    send: {
      create: (body: TaskBody) =>
        tasksApi.add(params.projectId ?? '', {
          ...body,
          ...(params.parentId ? { parent_id: params.parentId } : {}),
        }),
      update: (id: string, body: TaskBody & { version: number }) => tasksApi.update(id, body),
    },
    refresh: AFTER_TASK_CHANGE,
    schema: createTaskSchema,
    empty: EMPTY_TASK,
    toValues: toTaskValues,
    toBody: toTaskBody,
    apiFields: FIELDS,
    titles: {
      create: params.parentId ? 'projects.tasks.newSubtask' : 'projects.tasks.new',
      update: 'projects.tasks.edit',
      created: 'projects.tasks.done.created',
      saved: 'records.done.saved',
    },
    onSaved: (task: TaskRead, created) =>
      created
        ? router.replace({ pathname: ROUTES.projectTask, params: { taskId: task.id } })
        : goBack(),
  });
  const projectId = params.projectId ?? record?.project.id ?? '';
  const project = projects.useOne(projectId).data;
  const members = useMembersQuery(projectId, true).data ?? [];
  // Whoever left the project keeps their tasks, until somebody gives those to another.
  const left = (record?.assignees ?? []).filter(
    ({ id }) => !members.some(({ employee }) => employee.id === id),
  );
  const parts = usePartsQuery(projectId).data ?? [];
  const parent = tasks.useOne(params.parentId).data;
  const others = useMemo(
    () =>
      tasks.source(
        (item: TaskListItem) => ({
          id: item.id,
          label: item.title,
          description: words.number(item.task_no),
        }),
        { project_id: projectId },
      ),
    [projectId, words],
  );
  const subtask = Boolean(params.parentId ?? record?.parent_id);
  return {
    screen: {
      ...screen,
      allowed: screen.allowed && project?.can_plan !== false,
      readOnly:
        (project !== undefined && OVER.includes(project.status)) ||
        (record !== undefined && FINISHED.includes(record.status)),
    },
    control: form.control,
    /** What it belongs to: the task of a new subtask, or the project. */
    about: parent && !editing ? parent.title : (project?.name ?? ''),
    /** Null for a subtask, which stands where its task does. */
    parts: subtask
      ? null
      : [
          { value: '', label: t('projects.tasks.noPart') },
          ...parts.map(({ id, code, name }) => ({ value: id, label: `${code} ${name}` })),
        ],
    priorities: PRIORITIES.map((value) => ({ value, label: text.priority(value) })),
    members: [
      ...members.map((member) => ({
        value: member.employee.id,
        label: text.person(member),
        description: member.role ?? undefined,
      })),
      ...left.map((employee) => ({ value: employee.id, label: text.person({ employee }) })),
    ],
    others,
  };
}
