import { useTranslation } from 'react-i18next';

import { joinDetails } from '@/localization';

import type { InvoiceProblem, SupplierInvoiceRead } from '../api/invoicesApi';
import { useProcurementText } from './useProcurementText';

/** How what an invoice bills reads, and what of it doesn't match. */
export function useInvoiceText(invoice: SupplierInvoiceRead | undefined) {
  const { t } = useTranslation();
  const text = useProcurementText();
  const amount = (value: string | null) =>
    value === null ? '' : text.amount(value, invoice?.total.currency ?? '');
  return {
    amount,
    goods: (line: SupplierInvoiceRead['lines'][number]) => ({
      title: text.what(line),
      subtitle: joinDetails([
        text.quantity(line.quantity, line.unit),
        t('procurement.requests.line.each', { price: amount(line.unit_price) }),
      ]),
      meta: joinDetails([
        t('procurement.invoices.orderedAt', { price: amount(line.ordered_unit_price) }),
        t('procurement.orders.came', {
          quantity: text.quantity(line.received_quantity, line.unit),
        }),
      ]),
      value: amount(line.amount),
    }),
    charge: (charge: SupplierInvoiceRead['charges'][number]) => ({
      title: t(`procurement.invoices.charges.${charge.kind}`),
      subtitle: charge.description ?? undefined,
      value: amount(charge.amount),
    }),
    /** One thing that doesn't match, in a sentence. */
    problem: ({ problem, order_line_id: id, billed, expected }: InvoiceProblem) => {
      const line = invoice?.lines.find((each) => each.order_line_id === id);
      const counted = (quantity: string | null) =>
        line && quantity !== null ? text.quantity(quantity, line.unit) : '';
      const say = problem === 'quantity_over_received' ? counted : amount;
      return t(`procurement.invoices.problems.${problem}`, {
        what: line ? text.what(line) : '',
        billed: say(billed),
        expected: say(expected),
      });
    },
  };
}
