import { router, useLocalSearchParams } from 'expo-router';
import { useTranslation } from 'react-i18next';

import { ROUTES } from '@/config/routes';
import { useSentRecord } from '@/features/approvals';
import { joinDetails } from '@/localization';
import { usePermissions } from '@/permissions';

import {
  type PurchaseRequestLineRead,
  purchaseRequestsApi,
  type RfqListItem,
} from '../api/purchasingApi';
import { useOrderRow } from './useOrderRow';
import {
  AFTER_REQUEST_CHANGE,
  purchaseOrders,
  purchaseRequests,
  rfqs,
  VIEW,
} from './useProcurementQueries';
import { useProcurementText } from './useProcurementText';
import { usePurchaseRequestActions } from './usePurchaseRequestActions';

/** One purchase request: what it asks for, who decides, and what suppliers are asked for it. The
 * API shows it to whoever is asked to approve it too, so the page needs no grant of its own. */
export function usePurchaseRequestScreen() {
  const { t } = useTranslation();
  const text = useProcurementText();
  const { can, moduleOn } = usePermissions();
  const { purchaseRequestId = '' } = useLocalSearchParams<{ purchaseRequestId: string }>();
  const allowed = moduleOn('procurement');
  const query = purchaseRequests.useOne(purchaseRequestId, allowed);
  const request = query.data;
  const outcome = useSentRecord({
    record: request,
    withdraw: ({ id, ...body }, headers) => purchaseRequestsApi.act(id, 'withdraw', body, headers),
    refresh: AFTER_REQUEST_CHANGE,
    changer: request?.can_manage,
  });
  const { items, types, cancel } = usePurchaseRequestActions(request);
  const asked = request?.status === 'approved' && can(VIEW);
  return {
    allowed,
    query,
    request,
    line: (line: PurchaseRequestLineRead) => ({
      title: text.what(line),
      subtitle: joinDetails([
        line.estimated_unit_price &&
          t('procurement.requests.line.each', {
            price: text.amount(line.estimated_unit_price, request?.currency_code ?? ''),
          }),
        line.note,
      ]),
      value: text.quantity(line.quantity, line.unit),
    }),
    /** What suppliers are asked for it: only of an approved one. */
    rfqs: {
      shown: asked,
      query: rfqs.useList('', asked, { purchase_request_id: purchaseRequestId }),
      row: ({ id, title, number, quotation_count: quoted, supplier_count: all }: RfqListItem) => ({
        title,
        subtitle: joinDetails([
          number,
          t('procurement.rfqs.answers', { quoted: text.number(quoted), asked: text.number(all) }),
        ]),
        onPress: () => router.push({ pathname: ROUTES.rfq, params: { rfqId: id } }),
      }),
    },
    /** What of it is ordered. */
    orders: {
      query: purchaseOrders.useList('', asked, { purchase_request_id: purchaseRequestId }),
      row: useOrderRow(),
    },
    outcome: { ...outcome, more: items },
    types,
    cancel,
  };
}
