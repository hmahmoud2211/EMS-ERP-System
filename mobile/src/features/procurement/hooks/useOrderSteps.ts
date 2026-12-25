import { useTranslation } from 'react-i18next';

import { useRecordAction } from '@/hooks/useRecordAction';

import { purchaseOrdersApi } from '../api/orderingApi';
import { AFTER_ORDER_CHANGE } from './useProcurementQueries';
import { useReasonSheet } from './useReasonSheet';

type Step = 'revise' | 'close' | 'cancel';
interface About {
  id: string;
  version: number;
}

function useStep(step: Step) {
  const { t } = useTranslation();
  return useReasonSheet<About>({
    send: ({ id, version }, reason, headers) =>
      purchaseOrdersApi.act(id, step, { version, reason }, headers),
    refresh: AFTER_ORDER_CHANGE,
    title: t(`procurement.orders.${step}.title`),
    message: t(`procurement.orders.${step}.message`),
    label: t('procurement.orders.reason'),
    confirmLabel: t(`procurement.orders.actions.${step}`),
    done: t(`procurement.orders.${step}.done`),
    destructive: step !== 'revise',
    required: true,
  });
}

/** That the supplier has the order: whoever buys sends it, and says so here. */
function useSend() {
  const { t } = useTranslation();
  const { run } = useRecordAction(
    ({ id, version }: About, headers) => purchaseOrdersApi.act(id, 'send', { version }, headers),
    AFTER_ORDER_CHANGE,
  );
  return (send: About) =>
    void run({
      send,
      confirm: {
        title: t('procurement.orders.send.title'),
        message: t('procurement.orders.send.message'),
        confirmLabel: t('procurement.orders.actions.send'),
      },
      done: t('procurement.orders.send.done'),
    });
}

/** What moves an approved order on, ends it, or opens it for changes, the last two with why
 * (D-169). */
export function useOrderSteps() {
  const send = useSend();
  const revise = useStep('revise');
  const close = useStep('close');
  const cancel = useStep('cancel');
  return { send, revise, close, cancel, sheets: [revise.sheet, close.sheet, cancel.sheet] };
}
