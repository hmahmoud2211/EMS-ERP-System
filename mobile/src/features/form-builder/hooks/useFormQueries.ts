import { useQuery } from '@tanstack/react-query';
import { useMemo } from 'react';

import { createQueryKeys, resourceQueries } from '@/api';
import { useRecordOption } from '@/hooks/useRecordOption';

import { formsApi, formVersionsApi } from '../api/formsApi';

export const forms = resourceQueries('form-definitions', formsApi);
export const formVersionKeys = createQueryKeys('form-versions');

export function useFormVersionsQuery(formId: string, enabled: boolean) {
  return useQuery({
    queryKey: [...formVersionKeys.lists(), formId],
    queryFn: ({ signal }) => formVersionsApi.list(formId, signal),
    enabled,
  });
}

export function useFormVersionQuery(versionId: string, enabled: boolean) {
  return useQuery({
    queryKey: formVersionKeys.detail(versionId),
    queryFn: ({ signal }) => formVersionsApi.get(versionId, signal),
    enabled,
  });
}

/** The forms in use, to pick from. */
export function useFormSource() {
  const toOption = useRecordOption();
  return useMemo(() => forms.source(toOption, { active: true }), [toOption]);
}
