import { useLocalSearchParams } from 'expo-router';
import { useMemo } from 'react';

import { parseFormDefinition } from '@/components';
import { usePermissions } from '@/permissions';

import { useFormVersionQuery } from './useFormQueries';

/** A version as the app renders it to a requester. */
export function useFormPreviewScreen() {
  const { can } = usePermissions();
  const { versionId = '' } = useLocalSearchParams<{ versionId: string }>();
  const allowed = can('approvals.workflows.view');
  const query = useFormVersionQuery(versionId, allowed);
  const definition = useMemo(() => {
    const parsed = query.data ? parseFormDefinition(query.data) : null;
    return parsed && parsed.sections.length > 0 ? parsed : null;
  }, [query.data]);
  return { allowed, query, definition };
}
