import { router, useLocalSearchParams } from 'expo-router';
import { useTranslation } from 'react-i18next';

import type { ActionItem } from '@/components';
import { ROUTES } from '@/config/routes';
import { usePermissions } from '@/permissions';

import { useQuotationPdf } from './useQuotationPdf';
import { quotations, useRevisionQuery } from './useSalesQueries';
import { useSalesText } from './useSalesText';

/** One revision of a quotation, as it was kept: read-only, its PDF, and what changed around it. */
export function useRevisionScreen() {
  const { t } = useTranslation();
  const text = useSalesText();
  const { moduleOn } = usePermissions();
  const params = useLocalSearchParams<{ quotationId: string; revisionNo: string }>();
  const quotationId = params.quotationId ?? '';
  const no = Number(params.revisionNo) || 0;
  const allowed = moduleOn('sales');
  const query = useRevisionQuery(quotationId, no, allowed);
  const latest = quotations.useOne(quotationId, allowed).data?.revision_no;
  const revision = query.data;
  const pdf = useQuotationPdf(
    revision ? { quotationId, revisionNo: no, approved: revision.approved_at !== null } : null,
  );
  const compare = (from: number, to: number) =>
    router.push({
      pathname: ROUTES.compareRevisions,
      params: { quotationId, from: String(from), to: String(to) },
    });
  const actions: ActionItem[] = [];
  if (no > 1) {
    actions.push({
      key: 'previous',
      label: t('sales.compare.with', { revision: text.revision(no - 1) }),
      icon: 'compare-horizontal',
      onPress: () => compare(no - 1, no),
    });
  }
  if (latest !== undefined && latest > no) {
    actions.push({
      key: 'latest',
      label: t('sales.compare.with', { revision: text.revision(latest) }),
      icon: 'compare-horizontal',
      onPress: () => compare(no, latest),
    });
  }
  if (pdf.item) actions.push(pdf.item);
  return {
    allowed,
    query,
    revision,
    title: text.revision(no),
    actions,
    languages: pdf.languages,
  };
}
