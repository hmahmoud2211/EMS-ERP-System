import { useQuery } from '@tanstack/react-query';

import { fetchAllPages } from '@/api';
import { usePermissions } from '@/permissions';

import { documentLinksApi } from '../api/documentsApi';
import { documentLinks } from './useDocumentQueries';

/** All of a record's documents that the user sees, for another module to name one of them, such
 * as a tender's technical offer (D-129). A record keeps a few, so they come in one answer. */
export function useRecordLinks(type: string, id: string) {
  const { moduleOn } = usePermissions();
  return useQuery({
    queryKey: [...documentLinks.keys.all, 'whole', type, id],
    queryFn: ({ signal }) =>
      fetchAllPages(
        (request) =>
          documentLinksApi.list('', request, { limit: 100, record_type: type, record_id: id }),
        signal,
      ),
    enabled: moduleOn('documents') && id !== '',
  });
}
