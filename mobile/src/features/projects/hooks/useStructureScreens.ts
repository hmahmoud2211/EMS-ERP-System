import { useQuery } from '@tanstack/react-query';
import { router, useLocalSearchParams } from 'expo-router';
import { useTranslation } from 'react-i18next';

import { ROUTES } from '@/config/routes';
import { useDeleteAction } from '@/hooks/useDeleteAction';
import { useRecordForm } from '@/hooks/useRecordForm';
import { useRecordTree } from '@/hooks/useRecordTree';
import { goBack } from '@/navigation/goBack';
import { usePermissions } from '@/permissions';
import { changedPart } from '@/utils/changedPart';
import type { TreeRow } from '@/utils/recordTree';

import { type PartRead, partsApi } from '../api/planApi';
import { OVER } from '../constants/projectLooks';
import { createPartSchema, type PartValues } from '../schemas/planSchemas';
import { EMPTY_PART, possibleParents, toPartBody, toPartValues } from '../utils/planValues';
import { PLAN, partsQuery, usePartQuery, usePartsQuery } from './usePlanQueries';
import { AFTER_PROJECT_CHANGE, projects, VIEW } from './useProjectQueries';

// An outline's records have a name in each language; a part has one name.
const toOutline = (parts: PartRead[]) =>
  parts.map((part) => ({ ...part, name_en: part.name, name_ar: null }));
type OutlinePart = ReturnType<typeof toOutline>[number];

function useProjectOfRoute() {
  const { can } = usePermissions();
  const { projectId = '' } = useLocalSearchParams<{ projectId: string }>();
  const project = projects.useOne(projectId, can(VIEW)).data;
  return { projectId, project, over: project !== undefined && OVER.includes(project.status) };
}

/** The parts of a project's work as an outline (D-136); each opens for whoever plans it. */
export function useStructureScreen() {
  const { t } = useTranslation();
  const { can } = usePermissions();
  const allowed = can(VIEW);
  const { projectId, project, over } = useProjectOfRoute();
  const plans = project?.can_plan === true && !over;
  const { search, query, toggle } = useRecordTree(
    useQuery({ ...partsQuery(projectId, allowed), select: toOutline }),
    (part) => part.parent_id,
  );
  return {
    allowed,
    search,
    query,
    row: ({ item, depth, hasChildren, expanded }: TreeRow<OutlinePart>) => ({
      title: item.name,
      subtitle: item.code,
      inactive: false,
      depth,
      expanded,
      toggle: hasChildren ? () => toggle(item.id) : undefined,
      open: plans
        ? () =>
            router.push({ pathname: ROUTES.projectPart, params: { projectId, partId: item.id } })
        : undefined,
    }),
    create: plans && {
      label: t('projects.structure.new'),
      onPress: () => router.push({ pathname: ROUTES.newProjectPart, params: { projectId } }),
    },
  };
}

/** A part of a project's work: its name, and where it stands. Its code follows from that. */
export function usePartFormScreen() {
  const { t } = useTranslation();
  const { projectId, project, over } = useProjectOfRoute();
  const parts = usePartsQuery(projectId).data ?? [];
  const { form, record, screen } = useRecordForm({
    param: 'partId',
    permissions: { create: PLAN, update: PLAN },
    useRecord: (id, enabled) => usePartQuery(projectId, id, enabled),
    send: {
      create: async (body: ReturnType<typeof toPartBody>) =>
        changedPart(await partsApi.add(projectId, { ...body, name: body.name ?? '' }), parts),
      update: async (id: string, body: ReturnType<typeof toPartBody> & { version: number }) =>
        changedPart(await partsApi.change(projectId, id, body), [], id),
    },
    refresh: AFTER_PROJECT_CHANGE,
    schema: createPartSchema,
    empty: EMPTY_PART,
    toValues: toPartValues,
    toBody: toPartBody,
    apiFields: Object.keys(EMPTY_PART) as (keyof PartValues)[],
    titles: {
      create: 'projects.structure.new',
      update: 'projects.structure.edit',
      created: 'records.done.created',
      saved: 'records.done.saved',
    },
  });
  const actions = useDeleteAction({
    send: (id) => partsApi.remove(projectId, id),
    refresh: AFTER_PROJECT_CHANGE,
    record,
    name: record?.name ?? '',
    message: t('projects.structure.deleteMessage'),
    onDeleted: () => goBack(),
  });
  return {
    screen: {
      ...screen,
      allowed: screen.allowed && project?.can_plan !== false,
      readOnly: over,
      actions: over ? [] : actions,
    },
    control: form.control,
    parents: [
      { value: '', label: t('projects.structure.top') },
      ...possibleParents(parts, record?.id).map(({ id, code, name }) => ({
        value: id,
        label: `${code} ${name}`,
      })),
    ],
  };
}
