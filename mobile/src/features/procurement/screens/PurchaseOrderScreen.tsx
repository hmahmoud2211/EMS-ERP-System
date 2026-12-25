import { useTranslation } from 'react-i18next';

import {
  AccessDeniedScreen,
  ChoiceSheet,
  LifecycleBadge,
  ListGroup,
  ListItem,
  QueryState,
  ReasonSheet,
  RelatedGroup,
  ScreenContainer,
} from '@/components';
import { SentRecordOutcome } from '@/features/approvals';
import { RecordDocuments } from '@/features/documents';

import { OrderCard } from '../components/OrderCard';
import { OrderRevisions } from '../components/OrderRevisions';
import { OrderTermsCard } from '../components/OrderTermsCard';
import { PURCHASE_ORDER } from '../constants/procurement';
import { usePurchaseOrderScreen } from '../hooks/usePurchaseOrderScreen';

/** A purchase order, for whoever made it, whoever decides on it, and whoever receives it. */
export function PurchaseOrderScreen() {
  const { t } = useTranslation();
  const { allowed, query, order, line, receipts, invoices, outcome, types, sheets } =
    usePurchaseOrderScreen();
  const title = order?.number ?? t('procurement.orders.one');
  if (!allowed) return <AccessDeniedScreen title={title} />;
  if (!order) {
    return (
      <ScreenContainer title={title}>
        <QueryState query={query} />
      </ScreenContainer>
    );
  }
  return (
    <ScreenContainer scroll title={title} named>
      <OrderCard order={order} />
      <ListGroup title={t('procurement.orders.lines')}>
        {order.lines.map((each) => (
          <ListItem key={each.id} {...line(each)} />
        ))}
      </ListGroup>
      <SentRecordOutcome {...outcome} />
      <OrderTermsCard order={order} />
      {receipts.shown && (
        <RelatedGroup
          title={t('procurement.receipts.title')}
          query={receipts.query}
          empty={t('procurement.receipts.none')}
          renderItem={(receipt) => <ListItem {...receipts.row(receipt)} />}
        />
      )}
      {invoices.shown && (
        <RelatedGroup
          title={t('procurement.invoices.title')}
          query={invoices.query}
          empty={t('procurement.invoices.none')}
          renderItem={(invoice) => {
            const { status, ...row } = invoices.row(invoice);
            return <ListItem {...row} trailing={<LifecycleBadge status={status} />} />;
          }}
        />
      )}
      <OrderRevisions revisions={order.revisions} />
      {order.can_view_prices && (
        <RecordDocuments
          record={{ type: PURCHASE_ORDER, id: order.id, canChange: order.can_manage }}
        />
      )}
      <ChoiceSheet {...types} />
      {sheets.map((sheet) => (
        <ReasonSheet key={sheet.confirmLabel} {...sheet} />
      ))}
    </ScreenContainer>
  );
}
