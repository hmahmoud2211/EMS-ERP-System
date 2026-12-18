import { router, useLocalSearchParams } from 'expo-router';

import { ROUTES } from '@/config/routes';
import { joinDetails, useFormatters } from '@/localization';
import { usePermissions } from '@/permissions';

import { useRevisionsQuery } from './useSalesQueries';
import { useSalesText } from './useSalesText';

/** A quotation's revisions, the newest first, each opening on its own. */
export function useRevisionsScreen() {
  const text = useSalesText();
  const format = useFormatters();
  const { moduleOn } = usePermissions();
  const { quotationId = '' } = useLocalSearchParams<{ quotationId: string }>();
  const allowed = moduleOn('sales');
  const query = useRevisionsQuery(quotationId, allowed);
  const rows = (query.data ?? []).map((revision) => ({
    key: String(revision.revision_no),
    title: text.revision(revision.revision_no),
    subtitle: joinDetails([text.money(revision.total, revision.currency_code), revision.title]),
    meta: joinDetails([format.dateTime(revision.created_at), revision.created_by?.display_name]),
    status: revision.status,
    onPress: () =>
      router.push({
        pathname: ROUTES.quotationRevision,
        params: { quotationId, revisionNo: String(revision.revision_no) },
      }),
  }));
  return { allowed, query, rows };
}
