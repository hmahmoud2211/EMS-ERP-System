import { useQuery } from '@tanstack/react-query';
import { useMemo } from 'react';

import { fetchAllPages, resourceQueries, useInfiniteListQuery } from '@/api';
import { useLocalizedName } from '@/localization';

import { categoriesApi, documentsApi, foldersApi, retentionPoliciesApi } from '../api/documentsApi';

export const documents = resourceQueries('documents', documentsApi);
export const folders = resourceQueries('document-folders', foldersApi);
export const categories = resourceQueries('document-categories', categoriesApi);
export const retentionPolicies = resourceQueries('retention-policies', retentionPoliciesApi);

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
  const name = useLocalizedName();
  return useMemo(
    () =>
      categories.source(
        (item) => ({
          id: item.id,
          label: name(item.name_en, item.name_ar),
          description: item.code,
        }),
        ACTIVE,
      ),
    [name],
  );
}

/** Retention policies to pick from. */
export function useRetentionPolicySource() {
  const name = useLocalizedName();
  return useMemo(
    () =>
      retentionPolicies.source(
        (item) => ({
          id: item.id,
          label: name(item.name_en, item.name_ar),
          description: item.code,
        }),
        ACTIVE,
      ),
    [name],
  );
}
