import { useQuery } from '@tanstack/react-query';
import { useMemo } from 'react';

import { fetchAllPages, resourceQueries, useInfiniteListQuery } from '@/api';
import { useRecordOption } from '@/hooks/useRecordOption';

import {
  categoriesApi,
  documentLinksApi,
  documentsApi,
  foldersApi,
  retentionPoliciesApi,
} from '../api/documentsApi';

export const documents = resourceQueries('documents', documentsApi);
export const folders = resourceQueries('document-folders', foldersApi);
export const categories = resourceQueries('document-categories', categoriesApi);
export const retentionPolicies = resourceQueries('retention-policies', retentionPoliciesApi);
export const documentLinks = resourceQueries('document-links', documentLinksApi);

/** A folder's own folders, or the ones at the top: tens, not thousands. */
export function useSubfoldersQuery(parentId: string | null, enabled: boolean) {
  const place = parentId ? { parent_id: parentId } : { parent_id__isnull: true };
  return useQuery({
    queryKey: [...folders.keys.lists(), 'inside', parentId],
    queryFn: ({ signal }) =>
      fetchAllPages((request) => foldersApi.list('', request, { ...place, limit: 100 }), signal),
    enabled,
  });
}

/** Every version of a document, the newest first. */
export function useVersionsQuery(documentId: string, enabled: boolean) {
  return useQuery({
    queryKey: [...documents.keys.detail(documentId), 'versions'],
    queryFn: ({ signal }) => documentsApi.versions(documentId, signal),
    enabled: enabled && documentId !== '',
  });
}

/** Who was given any version of a document to download, the latest first. */
export function useDownloadsQuery(documentId: string, enabled: boolean) {
  return useInfiniteListQuery({
    queryKey: [...documents.keys.detail(documentId), 'downloads'],
    fetchPage: (request) => documentsApi.downloads(documentId, request),
    enabled,
  });
}

/** Folders to put a document or a folder in. */
export function useFolderSource() {
  return useMemo(() => folders.source((item) => ({ id: item.id, label: item.name })), []);
}

// Pickers list active records only: one that is switched off takes nothing new.
const ACTIVE = { active: true } as const;

/** Kinds of documents to pick from. */
export function useCategorySource() {
  const toOption = useRecordOption();
  return useMemo(() => categories.source(toOption, ACTIVE), [toOption]);
}

/** Retention policies to pick from. */
export function useRetentionPolicySource() {
  const toOption = useRecordOption();
  return useMemo(() => retentionPolicies.source(toOption, ACTIVE), [toOption]);
}

/** Documents of the library to link to a record: those the user reads. */
export function useDocumentSource() {
  return useMemo(
    () =>
      documents.source((item) => ({ id: item.id, label: item.title, description: item.number })),
    [],
  );
}
