import { useLocalSearchParams } from 'expo-router';
import { useTranslation } from 'react-i18next';

import { useEmployeeSource } from '@/features/employees';
import { useDeleteAction } from '@/hooks/useDeleteAction';
import { useRecordForm } from '@/hooks/useRecordForm';
import { goBack } from '@/navigation/goBack';
import { changedPart } from '@/utils/changedPart';
import { orNull } from '@/validation/fields';

import { type MemberRead, projectsApi } from '../api/projectsApi';
import { OVER } from '../constants/projectLooks';
import { createMemberSchema, type MemberValues } from '../schemas/projectSchemas';
import {
  AFTER_PROJECT_CHANGE,
  MEMBERS,
  projects,
  useMemberQuery,
  useMembersQuery,
} from './useProjectQueries';
import { useProjectText } from './useProjectText';

interface MemberBody {
  employee_id: string;
  role: string | null;
}

const EMPTY: MemberValues = { employee_id: null, role: '' };

const toValues = (member: MemberRead): MemberValues => ({
  employee_id: member.employee.id,
  role: member.role ?? '',
});

const toBody = (values: MemberValues): MemberBody => ({
  employee_id: values.employee_id ?? '',
  role: orNull(values.role),
});

/** Somebody who works on a project, and what they do in it (D-135); or adding them. */
export function useMemberFormScreen() {
  const { t } = useTranslation();
  const text = useProjectText();
  const { projectId = '' } = useLocalSearchParams<{ projectId: string }>();
  const project = projects.useOne(projectId, projectId !== '').data;
  const before = useMembersQuery(projectId, project !== undefined).data ?? [];
  const { form, record, editing, screen } = useRecordForm({
    param: 'memberId',
    permissions: { create: MEMBERS, update: MEMBERS },
    useRecord: (id, enabled) => useMemberQuery(projectId, id, enabled),
    send: {
      create: async (body: MemberBody) =>
        changedPart(await projectsApi.addMember(projectId, body), before),
      // Who it is stays.
      update: async (id: string, { role, version }: MemberBody & { version: number }) =>
        changedPart(await projectsApi.changeMember(projectId, id, { role, version }), [], id),
    },
    refresh: AFTER_PROJECT_CHANGE,
    schema: createMemberSchema,
    empty: EMPTY,
    toValues,
    toBody,
    apiFields: ['employee_id', 'role'],
    titles: {
      create: 'projects.members.new',
      update: 'projects.members.edit',
      created: 'projects.members.added',
      saved: 'records.done.saved',
    },
  });
  const name = record ? text.person(record) : '';
  const actions = useDeleteAction({
    send: (id) => projectsApi.removeMember(projectId, id),
    refresh: AFTER_PROJECT_CHANGE,
    record: record ?? null,
    name,
    message: t('projects.members.removeMessage'),
    onDeleted: () => goBack(),
  });
  const over = project !== undefined && OVER.includes(project.status);
  return {
    screen: {
      ...screen,
      allowed: screen.allowed && project?.can_manage_members !== false,
      readOnly: over,
      actions: over ? [] : actions,
    },
    control: form.control,
    /** Who it is, once chosen; null while adding somebody. */
    person: editing ? name : null,
    employees: useEmployeeSource(),
  };
}
