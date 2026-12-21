import { router, useLocalSearchParams } from 'expo-router';

import { ROUTES } from '@/config/routes';
import { useRecordLinks } from '@/features/documents';
import { usePermissions } from '@/permissions';

import { useTenderActions } from './useTenderActions';
import { isPending, TENDER, tenders, VIEW } from './useTenderQueries';

/** One tender: what it is, its offers, its deadlines, its documents, and what may be done next. */
export function useTenderScreen() {
  const { can } = usePermissions();
  const { tenderId = '' } = useLocalSearchParams<{ tenderId: string }>();
  const allowed = can(VIEW);
  const query = tenders.useOne(tenderId, allowed);
  const tender = query.data;
  const links = useRecordLinks(TENDER, tenderId);
  const actions = useTenderActions(tender);
  const params = { tenderId };
  const technical = links.data?.find(({ id }) => id === tender?.technical_link_id);
  const changes = tender?.can_update === true;
  return {
    allowed,
    query,
    tender,
    actions,
    offers: {
      technicalTitle: technical?.document.title ?? null,
      onQuotation: tender?.quotation_id
        ? () =>
            router.push({
              pathname: ROUTES.quotation,
              params: { quotationId: tender.quotation_id ?? '' },
            })
        : null,
      onChoose:
        changes && tender?.status === 'open'
          ? () => router.push({ pathname: ROUTES.tenderOffers, params })
          : null,
    },
    deadlines: {
      deadlines: tender?.deadlines ?? [],
      editing:
        changes && tender && isPending(tender)
          ? {
              onDeadline: (deadlineId: string) =>
                router.push({ pathname: ROUTES.tenderDeadline, params: { ...params, deadlineId } }),
              onAdd: () => router.push({ pathname: ROUTES.newTenderDeadline, params }),
            }
          : null,
    },
  };
}
