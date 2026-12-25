import { type Href, router } from 'expo-router';
import { useTranslation } from 'react-i18next';

import type { ActionItem } from '@/components';
import { ROUTES } from '@/config/routes';
import { useRecordAction } from '@/hooks/useRecordAction';
import { usePermissions } from '@/permissions';

import { type SupplierInvoiceRead, supplierInvoicesApi } from '../api/invoicesApi';
import { AFTER_INVOICE_CHANGE, AFTER_RECEIPT_CHANGE, VIEW } from './useProcurementQueries';
import { useReasonSheet } from './useReasonSheet';

interface About {
  id: string;
  version: number;
}
type Step = 'approve' | 'reject' | 'cancel';

function useStep(step: Step) {
  const { t } = useTranslation();
  return useReasonSheet<About>({
    send: ({ id, version }, text, headers) => {
      const said = step === 'cancel' ? { reason: text } : { note: text };
      return supplierInvoicesApi.act(id, step, { version, ...said }, headers);
    },
    // A cancelled one takes back what its charges added to the stock.
    refresh: AFTER_RECEIPT_CHANGE,
    title: t(`procurement.invoices.${step}.title`),
    message: t(`procurement.invoices.${step}.message`),
    label: t(step === 'approve' ? 'procurement.bank.approveNote' : 'procurement.orders.reason'),
    confirmLabel: t(`procurement.invoices.actions.${step}`),
    done: t(`procurement.invoices.${step}.done`),
    destructive: step !== 'approve',
    required: step !== 'approve',
  });
}

/** What the user may do with a supplier's invoice (D-171): compare it again, decide on one that
 * doesn't match, spread its charges over the goods, or cancel one entered by mistake. */
export function useInvoiceActions(invoice: SupplierInvoiceRead | undefined) {
  const { t } = useTranslation();
  const { can } = usePermissions();
  const approve = useStep('approve');
  const reject = useStep('reject');
  const cancel = useStep('cancel');
  const sheets = [approve.sheet, reject.sheet, cancel.sheet];
  const match = useRecordAction(
    ({ id, version }: About, headers) => supplierInvoicesApi.act(id, 'match', { version }, headers),
    AFTER_INVOICE_CHANGE,
  );
  const undo = useRecordAction(
    ({ id, version }: About, headers) =>
      supplierInvoicesApi.act(id, 'undo-spread', { version }, headers),
    AFTER_RECEIPT_CHANGE,
  );
  if (!invoice) return { items: [], sheets };
  const { id, version, status, can_manage: manages, can_decide: decides } = invoice;
  const about = { id, version };
  const payable = status === 'matched' || status === 'approved';
  const open = (to: Href) => () => router.push(to);
  const item = (
    key: 'match' | 'approve' | 'reject' | 'spread' | 'undo' | 'order' | 'cancel',
    rest: Pick<ActionItem, 'icon' | 'onPress' | 'destructive'>,
  ): ActionItem => ({ key, label: t(`procurement.invoices.actions.${key}`), ...rest });
  const items: ActionItem[] = [];
  if (status === 'exception' && decides) {
    items.push(
      item('approve', { icon: 'check-circle-outline', onPress: () => approve.open(about) }),
      item('reject', {
        icon: 'close-circle-outline',
        destructive: true,
        onPress: () => reject.open(about),
      }),
    );
  }
  if (status === 'exception' && manages) {
    const again = { send: about, done: t('procurement.invoices.matchDone') };
    items.push(item('match', { icon: 'sync', onPress: () => void match.run(again) }));
  }
  if (payable && manages && invoice.charges.length > 0 && !invoice.landed_cost) {
    const params = { supplierInvoiceId: id };
    items.push(
      item('spread', {
        icon: 'chart-tree',
        onPress: open({ pathname: ROUTES.spreadCharges, params }),
      }),
    );
  }
  if (manages && invoice.landed_cost) {
    const confirm = {
      title: t('procurement.invoices.undo.title'),
      message: t('procurement.invoices.undo.message'),
      confirmLabel: t('procurement.invoices.actions.undo'),
    };
    const back = { send: about, confirm, done: t('procurement.invoices.undo.done') };
    items.push(item('undo', { icon: 'backup-restore', onPress: () => void undo.run(back) }));
  }
  if (invoice.purchase_order && can(VIEW)) {
    const params = { purchaseOrderId: invoice.purchase_order.id };
    items.push(
      item('order', {
        icon: 'clipboard-list-outline',
        onPress: open({ pathname: ROUTES.purchaseOrder, params }),
      }),
    );
  }
  if (manages && status !== 'cancelled') {
    items.push(
      item('cancel', { icon: 'cancel', destructive: true, onPress: () => cancel.open(about) }),
    );
  }
  return { items, sheets };
}
