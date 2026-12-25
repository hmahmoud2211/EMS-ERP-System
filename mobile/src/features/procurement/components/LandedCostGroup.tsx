import { useTranslation } from 'react-i18next';

import { ListGroup, ListItem } from '@/components';
import { joinDetails } from '@/localization';

import type { LandedCostRead } from '../api/invoicesApi';
import { useProcurementText } from '../hooks/useProcurementText';

/** The charges of an invoice over the goods they were paid for, in the organization's currency:
 * how much each took, and how much of that its stock is worth more. */
export function LandedCostGroup({ landed }: { landed: LandedCostRead }) {
  const { t } = useTranslation();
  const text = useProcurementText();
  const { currency } = landed.total;
  return (
    <ListGroup title={t('procurement.invoices.landed.title')}>
      <ListItem
        title={t(`procurement.invoices.landed.by.${landed.basis}`)}
        subtitle={joinDetails([landed.spread_by?.display_name, text.moment(landed.created_at)])}
        value={text.money(landed.total)}
      />
      {landed.lines.map((line) => (
        <ListItem
          key={line.receipt_line_id}
          title={
            line.product ? text.named(line.product) : t('procurement.invoices.landed.notStocked')
          }
          subtitle={joinDetails([
            line.goods_receipt.number,
            t('procurement.invoices.landed.stock', {
              amount: text.amount(line.stock_value, currency),
            }),
          ])}
          value={text.amount(line.amount, currency)}
        />
      ))}
    </ListGroup>
  );
}
