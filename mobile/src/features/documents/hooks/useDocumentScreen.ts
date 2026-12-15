import { useLocalSearchParams } from 'expo-router';

import { useApprovalQuery } from '@/features/approvals';
import { usePermissions } from '@/permissions';

import { documents, useVersionsQuery } from './useDocumentQueries';
import { useDocumentActions } from './useDocumentActions';

/**
 * One document. Who may read it depends on its owner, its level, and its approval (D-092), so
 * the API decides; someone else gets its "not found".
 */
export function useDocumentScreen() {
  const { moduleOn } = usePermissions();
  const { documentId = '' } = useLocalSearchParams<{ documentId: string }>();
  const query = documents.useOne(documentId);
  const document = query.data;
  const instanceId = document?.approval?.workflow_instance_id;
  const approval = useApprovalQuery(instanceId, moduleOn('approvals')).data;
  return {
    query,
    document,
    versions: useVersionsQuery(documentId, document !== undefined).data,
    approval,
    actions: useDocumentActions(document, approval?.cancellable_in_review ?? false),
  };
}
