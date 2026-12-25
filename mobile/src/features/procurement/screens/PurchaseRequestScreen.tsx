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

import { RequestCard } from '../components/RequestCard';
import { PURCHASE_REQUEST } from '../constants/procurement';
import { usePurchaseRequestScreen } from '../hooks/usePurchaseRequestScreen';

/** A purchase request, for whoever asked, whoever decides on it, and whoever purchases it. */
export function PurchaseRequestScreen() {
  const { t } = useTranslation();
  const { allowed, query, request, line, rfqs, orders, outcome, types, cancel } =
    usePurchaseRequestScreen();
  const title = request?.number ?? t('procurement.requests.one');
  if (!allowed) return <AccessDeniedScreen title={title} />;
  if (!request) {
    return (
      <ScreenContainer title={title}>
        <QueryState query={query} />
      </ScreenContainer>
    );
  }
  return (
    <ScreenContainer scroll title={title} named>
      <RequestCard request={request} />
      <ListGroup title={t('procurement.requests.lines')}>
        {request.lines.map((each) => (
          <ListItem key={each.id} {...line(each)} />
        ))}
      </ListGroup>
      <SentRecordOutcome {...outcome} />
      {rfqs.shown && (
        <>
          <RelatedGroup
            title={t('procurement.rfqs.title')}
            query={rfqs.query}
            empty={t('procurement.rfqs.empty')}
            renderItem={(rfq) => <ListItem {...rfqs.row(rfq)} />}
          />
          <RelatedGroup
            title={t('procurement.orders.title')}
            query={orders.query}
            empty={t('procurement.orders.empty')}
            renderItem={(order) => {
              const { status, ...row } = orders.row(order);
              return <ListItem {...row} trailing={<LifecycleBadge status={status} />} />;
            }}
          />
        </>
      )}
      <RecordDocuments
        record={{ type: PURCHASE_REQUEST, id: request.id, canChange: request.can_manage }}
      />
      <ChoiceSheet {...types} />
      <ReasonSheet {...cancel} />
    </ScreenContainer>
  );
}
