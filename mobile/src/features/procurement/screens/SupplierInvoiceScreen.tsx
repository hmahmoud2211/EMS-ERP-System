import { useTranslation } from 'react-i18next';

import {
  AccessDeniedScreen,
  ActionList,
  ListGroup,
  ListItem,
  NoticeCard,
  QueryState,
  ReasonSheet,
  ScreenContainer,
} from '@/components';
import { RecordDocuments } from '@/features/documents';

import { InvoiceCard } from '../components/InvoiceCard';
import { LandedCostGroup } from '../components/LandedCostGroup';
import { SUPPLIER_INVOICE } from '../constants/procurement';
import { useSupplierInvoiceScreen } from '../hooks/useSupplierInvoiceScreen';

/** A supplier's invoice beside what was ordered and came, and what becomes of it. */
export function SupplierInvoiceScreen() {
  const { t } = useTranslation();
  const { allowed, query, invoice, text, involved, items, sheets } = useSupplierInvoiceScreen();
  const title = invoice?.number ?? t('procurement.invoices.one');
  if (!allowed) return <AccessDeniedScreen title={title} />;
  if (!invoice) {
    return (
      <ScreenContainer title={title}>
        <QueryState query={query} />
      </ScreenContainer>
    );
  }
  return (
    <ScreenContainer scroll title={title} named>
      <InvoiceCard invoice={invoice} />
      {invoice.problems.length > 0 && (
        <NoticeCard
          tone="warning"
          title={t('procurement.invoices.problemsTitle')}
          message={invoice.problems.map(text.problem).join('\n')}
        />
      )}
      {involved && (
        <NoticeCard
          title={t('procurement.bank.waitsTitle')}
          message={t('procurement.invoices.involved')}
        />
      )}
      <ActionList title={t('actions.title')} items={items} />
      {invoice.lines.length > 0 && (
        <ListGroup title={t('procurement.invoices.goods')}>
          {invoice.lines.map((line) => (
            <ListItem key={line.id} {...text.goods(line)} />
          ))}
        </ListGroup>
      )}
      {invoice.charges.length > 0 && (
        <ListGroup title={t('procurement.invoices.chargesTitle')}>
          {invoice.charges.map((charge) => (
            <ListItem key={charge.id} {...text.charge(charge)} />
          ))}
        </ListGroup>
      )}
      {invoice.landed_cost && <LandedCostGroup landed={invoice.landed_cost} />}
      <RecordDocuments
        record={{ type: SUPPLIER_INVOICE, id: invoice.id, canChange: invoice.can_manage }}
      />
      {sheets.map((sheet) => (
        <ReasonSheet key={sheet.confirmLabel} {...sheet} />
      ))}
    </ScreenContainer>
  );
}
