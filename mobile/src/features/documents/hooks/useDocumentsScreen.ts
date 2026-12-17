import { router, useLocalSearchParams } from 'expo-router';
import { useTranslation } from 'react-i18next';

import { ROUTES } from '@/config/routes';
import { useListSearch } from '@/hooks/useListSearch';
import { useListSort } from '@/hooks/useListSort';
import { useStatusFilter } from '@/hooks/useStatusFilter';
import { usePermissions } from '@/permissions';

import type { DocumentStatus } from '../api/documentsApi';
import { DOCUMENT_FILTERS } from '../utils/documentStatuses';
import { documents, folders, useSubfoldersQuery } from './useDocumentQueries';

/**
 * The documents browser (`documents.view`): one folder at a time, its folders first. A search or
 * a status looks through every document the user may read instead, wherever it is.
 */
export function useDocumentsScreen() {
  const { t } = useTranslation();
  const { can } = usePermissions();
  const { folderId = '' } = useLocalSearchParams<{ folderId?: string }>();
  const allowed = can('documents.view');
  const search = useListSearch();
  const status = useStatusFilter<DocumentStatus>(DOCUMENT_FILTERS);
  const { sort, filters } = useListSort([
    { key: 'title', label: 'sort.recordTitle' },
    { key: 'changed', label: 'sort.latestChange', sort: '-updated_at' },
    { key: 'expiry', label: 'sort.expiry', sort: 'expires_on' },
    { key: 'number', label: 'sort.number', sort: 'number' },
  ]);
  const browsing = !search.filtered && !status.filtered;
  const place = folderId ? { folder_id: folderId } : { folder_id__isnull: true };
  const folder = folders.useOne(folderId, allowed);
  const inside = useSubfoldersQuery(folderId || null, allowed && browsing);
  const params = folderId ? { folderId } : undefined;
  return {
    allowed,
    title: folder.data?.name ?? t('modules.documents.title'),
    // Gone, or too confidential for the user now: the list alone would look empty.
    missing: folder.isError ? folder : null,
    search,
    filter: status.filter,
    filtered: !browsing,
    clear: () => {
      search.clear();
      status.clear();
    },
    browsing,
    sort,
    query: documents.useList(search.term, allowed, {
      ...(browsing ? place : status.filters),
      ...filters,
    }),
    folder: folder.data,
    subfolders: inside.data ?? [],
    openDocument: (documentId: string) =>
      router.push({ pathname: ROUTES.document, params: { documentId } }),
    manage: can('documents.folders.manage')
      ? {
          add: () =>
            router.push({
              pathname: ROUTES.newFolder,
              params: folderId ? { parentId: folderId } : undefined,
            }),
          edit: params && (() => router.push({ pathname: ROUTES.editFolder, params })),
        }
      : null,
    create: can('documents.create')
      ? {
          label: t('documents.upload'),
          onPress: () => router.push({ pathname: ROUTES.uploadDocument, params }),
        }
      : null,
  };
}
