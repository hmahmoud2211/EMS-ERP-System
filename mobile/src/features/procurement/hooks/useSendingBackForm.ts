import { router } from 'expo-router';
import { useState } from 'react';
import { useFormState, useWatch } from 'react-hook-form';
import { useTranslation } from 'react-i18next';

import { useToast } from '@/components';
import { ROUTES } from '@/config/routes';
import { useStockSources } from '@/features/inventory';
import type { ActionHeaders } from '@/hooks/useActionKey';
import { isStepUpCancelled } from '@/hooks/useStepUp';
import { useStepUpMutation } from '@/hooks/useStepUpMutation';
import { useToday } from '@/hooks/useToday';
import { goBack } from '@/navigation/goBack';
import { withRenamedFields } from '@/validation/renameApiFields';
import { useApiForm } from '@/validation/useApiForm';

import { type GoodsReceiptRead, goodsReceiptsApi, purchaseReturnsApi } from '../api/orderingApi';
import { RETURN_REASONS } from '../constants/procurement';
import {
  createSendingBackSchema,
  type SendingBackKind,
  type SendingBackValues,
} from '../schemas/sendingBackSchema';
import {
  SENDING_BACK_API_FIELDS,
  sendingBackField,
  startSendingBack,
  toInspectionBody,
  toReturnBody,
} from '../utils/sendingBackValues';
import { useLeftProblem } from './useLeftProblem';
import { AFTER_RECEIPT_CHANGE } from './useProcurementQueries';
import { useProcurementText } from './useProcurementText';
import { useReceiptLineText } from './useReceiptLineText';

/** Inspecting what came, or sending some of it back to its supplier (D-170). What goes back leaves
 * the stock at once, from the bin that it is in now. */
export function useSendingBackForm(receipt: GoodsReceiptRead, kind: SendingBackKind) {
  const { t } = useTranslation();
  const toast = useToast();
  const text = useProcurementText();
  const today = useToday();
  const lineText = useReceiptLineText();
  const sources = useStockSources();
  const [start] = useState(() => startSendingBack(receipt, kind, lineText.name, today));
  const explain = useLeftProblem('procurement.receipts.onlyThere');
  const record = useStepUpMutation(async (values: SendingBackValues, headers: ActionHeaders) => {
    const rename = sendingBackField(values);
    if (kind === 'inspection') {
      const request = goodsReceiptsApi.inspect(receipt.id, toInspectionBody(values), headers);
      await withRenamedFields(request, rename, explain);
      return null;
    }
    const request = purchaseReturnsApi.create(toReturnBody(receipt.id, values), headers);
    return (await withRenamedFields(request, rename, explain)).id;
  }, AFTER_RECEIPT_CHANGE);
  const [schema] = useState(() => createSendingBackSchema(kind));
  const { form, formError, submitWith, unsaved } = useApiForm<SendingBackValues>({
    schema,
    defaultValues: start,
    apiFields: SENDING_BACK_API_FIELDS,
  });
  const { control, setValue } = form;
  const warehouseId = useWatch({ control, name: 'warehouse_id' });
  const lines = useWatch({ control, name: 'lines' });
  const { errors } = useFormState({ control, name: 'lines' });
  const save = submitWith(async (values) => {
    const returnId = await record.mutateAsync(values);
    toast(t(`procurement.sendingBack.done.${kind}`));
    if (returnId === null) return goBack(ROUTES.goodsReceipts);
    router.replace({ pathname: ROUTES.purchaseReturn, params: { purchaseReturnId: returnId } });
  }, isStepUpCancelled);
  return {
    kind,
    control,
    setValue,
    today,
    earliest: receipt.received_on,
    lines,
    problem: errors.lines?.root?.message ?? errors.lines?.message,
    reasons: RETURN_REASONS.map((value) => ({
      value,
      label: t(`procurement.returns.reasons.${value}`),
    })),
    warehouseId,
    warehouses: sources.warehouses,
    warehouseLabel: receipt.warehouse ? text.named(receipt.warehouse) : undefined,
    bins: sources.bins(warehouseId),
    /** A bin is one warehouse's. */
    onWarehouse: () =>
      lines.forEach((_, index) => {
        setValue(`lines.${index}.location_id`, null);
        setValue(`lines.${index}.location_name`, '');
      }),
    screen: { onSave: () => void save(), saving: record.isPending, unsaved, formError },
  };
}
export type SendingBackFormState = ReturnType<typeof useSendingBackForm>;
