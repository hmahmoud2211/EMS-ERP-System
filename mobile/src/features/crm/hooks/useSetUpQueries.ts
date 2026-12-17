import { useQuery } from '@tanstack/react-query';
import { useMemo } from 'react';

import { createQueryKeys, resourceQueries } from '@/api';
import { useLocalizedName } from '@/localization';

import { CRM_LISTS, type CrmListId, type StageRead, stagesApi } from '../api/setUpApi';

export const stageKeys = createQueryKeys('crm-stages');

/** The stages of the pipeline in their order, also those out of use. */
export function useStagesQuery(enabled = true) {
  return useQuery({
    queryKey: stageKeys.lists(),
    queryFn: ({ signal }) => stagesApi.all(signal),
    enabled,
  });
}

/** One of them, from the list. */
export function useStageQuery(stageId: string, enabled: boolean) {
  return useQuery({
    queryKey: stageKeys.lists(),
    queryFn: ({ signal }) => stagesApi.all(signal),
    enabled,
    select: (stages): StageRead => {
      const stage = stages.find(({ id }) => id === stageId);
      if (!stage) throw new Error('The stage is gone.');
      return stage;
    },
  });
}

export const crmLists = {
  segments: resourceQueries('crm-segments', CRM_LISTS.segments),
  sources: resourceQueries('crm-sources', CRM_LISTS.sources),
  reasons: resourceQueries('crm-reasons', CRM_LISTS.reasons),
} as const;

/** The entries of a list that are in use, to pick one from. */
export function useEntrySource(list: CrmListId) {
  const name = useLocalizedName();
  return useMemo(
    () =>
      crmLists[list].source(
        (entry) => ({ id: entry.id, label: name(entry.name_en, entry.name_ar) }),
        { active: true },
      ),
    [list, name],
  );
}
