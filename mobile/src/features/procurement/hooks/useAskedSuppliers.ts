import { router } from 'expo-router';
import { useState } from 'react';
import { useTranslation } from 'react-i18next';

import type { SheetChoice } from '@/components';
import { ROUTES } from '@/config/routes';
import { useRecordAction } from '@/hooks/useRecordAction';
import { joinDetails } from '@/localization';

import { type RfqRead, rfqsApi, type RfqSupplierRead } from '../api/purchasingApi';
import { RFQ_OPEN } from '../constants/procurement';
import { AFTER_RFQ_CHANGE } from './useProcurementQueries';
import { useProcurementText } from './useProcurementText';
import { useReasonSheet } from './useReasonSheet';

type Step = 'write' | 'open' | 'decline' | 'remove' | 'supplier';
interface Asked {
  rfqId: string;
  askedId: string;
  name: string;
}

/** The suppliers a request for quotation asks, and what may be done about each: writing down what
 * it quoted, that it won't quote, or, in a draft, not asking it. */
export function useAskedSuppliers(rfq: RfqRead | undefined) {
  const { t } = useTranslation();
  const text = useProcurementText();
  const [chosen, setChosen] = useState<RfqSupplierRead | null>(null);
  const [choosing, setChoosing] = useState(false);
  const { run } = useRecordAction(
    ({ rfqId, askedId }: Asked) => rfqsApi.dontAsk(rfqId, askedId),
    AFTER_RFQ_CHANGE,
  );
  const decline = useReasonSheet<Asked>({
    send: ({ rfqId, askedId }, note, headers) => rfqsApi.decline(rfqId, askedId, note, headers),
    refresh: AFTER_RFQ_CHANGE,
    title: ({ name }) => t('procurement.rfqs.declineTitle', { name }),
    message: t('procurement.rfqs.declineMessage'),
    label: t('procurement.rfqs.declineNote'),
    confirmLabel: t('procurement.rfqs.declineConfirm'),
    done: t('procurement.rfqs.declineDone'),
  });
  const { id: rfqId = '', status = 'draft' } = rfq ?? {};
  const manages = rfq?.can_manage === true;
  const stepsOf = ({ response, quotation_id: quotationId }: RfqSupplierRead): Step[] => {
    const steps: Step[] = [];
    if (quotationId && rfq?.can_view_prices) steps.push('open');
    // Whoever writes a quotation down sees prices.
    if (manages && status === 'sent' && response !== 'quoted') {
      if (rfq.can_view_prices) steps.push('write');
      if (response === 'waiting') steps.push('decline');
    }
    if (manages && status === 'draft') steps.push('remove');
    return [...steps, 'supplier'];
  };
  const take = (step: Step, asked: RfqSupplierRead) => {
    setChoosing(false);
    const { supplier, quotation_id: quotationId } = asked;
    const about = { rfqId, askedId: asked.id, name: text.named(supplier) };
    const supplierId = supplier.id;
    if (step === 'open' && quotationId) {
      router.push({ pathname: ROUTES.supplierQuotation, params: { quotationId } });
    } else if (step === 'write') {
      router.push({ pathname: ROUTES.newSupplierQuotation, params: { rfqId, supplierId } });
    } else if (step === 'decline') decline.open(about);
    else if (step === 'remove') {
      void run({
        send: about,
        confirm: {
          title: t('procurement.rfqs.removeTitle', { name: about.name }),
          message: t('procurement.rfqs.removeMessage'),
          confirmLabel: t('procurement.rfqs.answer.remove'),
          destructive: true,
        },
        done: t('procurement.rfqs.removeDone'),
      });
    } else router.push({ pathname: ROUTES.supplier, params: { supplierId } });
  };
  return {
    row: (asked: RfqSupplierRead) => ({
      title: text.named(asked.supplier),
      subtitle: joinDetails([asked.supplier.number, asked.contact?.name]),
      meta: asked.decline_note ?? undefined,
      response: asked.response,
      onPress: () => {
        setChosen(asked);
        setChoosing(true);
      },
    }),
    ask:
      manages && RFQ_OPEN.includes(status)
        ? () => router.push({ pathname: ROUTES.askSupplier, params: { rfqId } })
        : null,
    choice: {
      visible: choosing,
      onClose: () => setChoosing(false),
      title: chosen
        ? t('procurement.rfqs.answer.title', { name: text.named(chosen.supplier) })
        : '',
      choices: (chosen ? stepsOf(chosen) : []).map((step): SheetChoice<Step> => ({
        key: step,
        title: t(`procurement.rfqs.answer.${step}`),
      })),
      onChoose: (step: Step) => {
        if (chosen) take(step, chosen);
      },
    },
    decline: decline.sheet,
  };
}
