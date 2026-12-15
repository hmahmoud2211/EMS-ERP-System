import { router, useLocalSearchParams } from 'expo-router';
import { useMemo } from 'react';

import { useRecordForm } from '@/hooks/useRecordForm';
import { useStatusActions } from '@/hooks/useStatusActions';
import { useLocalizedName } from '@/localization';
import { usePermissions } from '@/permissions';
import { orNull } from '@/validation/fields';

import { type TeamRead, teamsApi } from '../api/structureApi';
import { createTeamSchema, type TeamValues } from '../schemas/structureSchemas';
import { departments as departmentQueries, teams } from './useStructureQueries';
import { useDepartmentSource } from './useStructureSources';

const MANAGE = 'organizations.teams.manage';

function toValues(team: TeamRead): TeamValues {
  return {
    code: team.code,
    name_en: team.name_en ?? '',
    name_ar: team.name_ar ?? '',
    department_id: team.department.id,
  };
}

function toBody(values: TeamValues) {
  return {
    code: values.code,
    name_en: orNull(values.name_en),
    name_ar: orNull(values.name_ar),
    department_id: values.department_id ?? '',
  };
}

function goBack() {
  if (router.canGoBack()) router.back();
}

/**
 * A new team in the department the route names, or a team's details and status
 * (`organizations.teams.manage`). A team may move to another department.
 */
export function useTeamFormScreen() {
  const name = useLocalizedName();
  const { can } = usePermissions();
  const { departmentId = null } = useLocalSearchParams<{ departmentId?: string }>();
  const departments = useDepartmentSource();
  const empty = useMemo<TeamValues>(
    () => ({ code: '', name_en: '', name_ar: '', department_id: departmentId }),
    [departmentId],
  );
  const form = useRecordForm({
    param: 'teamId',
    permissions: { create: MANAGE, update: MANAGE },
    useRecord: teams.useOne,
    send: { create: teamsApi.create, update: teamsApi.update },
    refresh: [teams.keys.all],
    schema: createTeamSchema,
    empty,
    toValues,
    toBody,
    apiFields: ['code', 'name_en', 'name_ar', 'department_id'],
    titles: {
      create: 'organizations.teams.new',
      update: 'organizations.teams.edit',
      created: 'records.done.created',
      saved: 'records.done.saved',
    },
  });
  const { record } = form;
  // A new team's department comes from the route: its name shows in the picker.
  const fromRoute = departmentQueries.useOne(departmentId, !form.editing).data;
  const department = record?.department ?? fromRoute;
  const actions = useStatusActions({
    api: teamsApi,
    refresh: teams.keys.all,
    record,
    name: record ? name(record.name_en, record.name_ar) : '',
    allowed: can(MANAGE),
    deletable: true,
    onDeleted: goBack,
  });
  return {
    ...form.screen,
    actions,
    control: form.form.control,
    departments,
    departmentLabel: department ? name(department.name_en, department.name_ar) : null,
  };
}
