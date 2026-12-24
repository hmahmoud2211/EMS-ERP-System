import { useTranslation } from 'react-i18next';

import {
  AccessDeniedScreen,
  ActionList,
  ListGroup,
  ListItem,
  QueryState,
  ScreenContainer,
} from '@/components';
import { RecordDocuments } from '@/features/documents';

import { QuotationCard } from '../components/QuotationCard';
import { SUPPLIER_QUOTATION } from '../constants/procurement';
import { useSupplierQuotationScreen } from '../hooks/useSupplierQuotationScreen';

/** What one supplier quoted, line by line. */
export function SupplierQuotationScreen() {
  const { t } = useTranslation();
  const { allowed, query, quotation, rfq, line, items, canChange } = useSupplierQuotationScreen();
  const title = t('procurement.quotations.one');
  if (!allowed) return <AccessDeniedScreen title={title} />;
  if (!quotation || !rfq) {
    return (
      <ScreenContainer title={title}>
        <QueryState query={query} />
      </ScreenContainer>
    );
  }
  return (
    <ScreenContainer scroll title={title}>
      <QuotationCard quotation={quotation} />
      <ListGroup title={t('procurement.quotations.prices')}>
        {rfq.lines.map((each) => (
          <ListItem key={each.id} {...line(each)} />
        ))}
      </ListGroup>
      <ActionList title={t('actions.title')} items={items} />
      <RecordDocuments record={{ type: SUPPLIER_QUOTATION, id: quotation.id, canChange }} />
    </ScreenContainer>
  );
}
