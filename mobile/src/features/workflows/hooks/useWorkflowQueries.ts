import { useQuery } from '@tanstack/react-query';
import { useMemo } from 'react';

import { createQueryKeys, resourceQueries } from '@/api';
import { useRecordOption } from '@/hooks/useRecordOption';

import {
  fetchApprovalCatalog,
  requestTypesApi,
  workflowsApi,
  workflowVersionsApi,
} from '../api/workflowsApi';
import { GENERIC_REQUEST } from '../utils/requestTypeValues';

export const workflows = resourceQueries('workflow-definitions', workflowsApi);
export const requestTypes = resourceQueries('request-types', requestTypesApi);
export const versionKeys = createQueryKeys('workflow-versions');

export function useWorkflowVersionsQuery(workflowId: string, enabled: boolean) {
  return useQuery({
    queryKey: [...versionKeys.lists(), workflowId],
    queryFn: ({ signal }) => workflowVersionsApi.list(workflowId, signal),
    enabled,
  });
}

export function useWorkflowVersionQuery(versionId: string, enabled: boolean) {
  return useQuery({
    queryKey: versionKeys.detail(versionId),
    queryFn: ({ signal }) => workflowVersionsApi.get(versionId, signal),
    enabled,
  });
}

export function useApprovalCatalogQuery(enabled: boolean) {
  return useQuery({
    queryKey: ['approval-catalog'],
    queryFn: ({ signal }) => fetchApprovalCatalog(signal),
    enabled,
  });
}

/** What people can ask for with a form, to pick from. */
export function useRequestTypeSource() {
  const toOption = useRecordOption();
  return useMemo(
    () => requestTypes.source(toOption, { active: true, entity_type: GENERIC_REQUEST }),
    [toOption],
  );
}

/** The workflows in use that route one kind of record, to pick from. */
export function useWorkflowSource(entityType: string | null) {
  const toOption = useRecordOption();
  return useMemo(
    () => workflows.source(toOption, { active: true, entity_type: entityType }),
    [toOption, entityType],
  );
}
