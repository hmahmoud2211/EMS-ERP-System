import { useTranslation } from 'react-i18next';

import {
  AccessDeniedScreen,
  ActionList,
  ListGroup,
  ListItem,
  QueryState,
  RelatedGroup,
  ScreenContainer,
} from '@/components';
import { RecordDocuments } from '@/features/documents';

import { ReceiptCard } from '../components/ReceiptCard';
import { GOODS_RECEIPT } from '../constants/procurement';
import { useGoodsReceiptScreen } from '../hooks/useGoodsReceiptScreen';

/** What a supplier delivered, whether it is good, and what went back. */
export function GoodsReceiptScreen() {
  const { t } = useTranslation();
  const { allowed, query, receipt, items, changes, ...rows } = useGoodsReceiptScreen();
  const title = receipt?.number ?? t('procurement.receipts.one');
  if (!allowed) return <AccessDeniedScreen title={title} />;
  if (!receipt) {
    return (
      <ScreenContainer title={title}>
        <QueryState query={query} />
      </ScreenContainer>
    );
  }
  return (
    <ScreenContainer scroll title={title} named>
      <ReceiptCard receipt={receipt} />
      <ListGroup title={t('procurement.receipts.lines')}>
        {receipt.lines.map((line) => (
          <ListItem key={line.id} {...rows.line(line)} />
        ))}
      </ListGroup>
      <ActionList title={t('actions.title')} items={items} />
      {receipt.inspections.length > 0 && (
        <ListGroup title={t('procurement.receipts.inspections')}>
          {receipt.inspections.map((inspection) => (
            <ListItem key={inspection.id} {...rows.inspection(inspection)} />
          ))}
        </ListGroup>
      )}
      <RelatedGroup
        title={t('procurement.returns.title')}
        query={rows.returns.query}
        empty={t('procurement.returns.none')}
        renderItem={(back) => <ListItem {...rows.returns.row(back)} />}
      />
      <RecordDocuments record={{ type: GOODS_RECEIPT, id: receipt.id, canChange: changes }} />
    </ScreenContainer>
  );
}
