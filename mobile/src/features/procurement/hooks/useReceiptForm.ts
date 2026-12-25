import { router } from 'expo-router';
import { useState } from 'react';
import { useWatch } from 'react-hook-form';
import { useTranslation } from 'react-i18next';

import { useToast } from '@/components';
import { ROUTES } from '@/config/routes';
import { useProductScan, useStockSources } from '@/features/inventory';
import { useFormLines } from '@/hooks/useFormLines';
import { isStepUpCancelled } from '@/hooks/useStepUp';
import { useStepUpMutation } from '@/hooks/useStepUpMutation';
import { useToday } from '@/hooks/useToday';
import { withRenamedFields } from '@/validation/renameApiFields';
import { useApiForm } from '@/validation/useApiForm';

import { goodsReceiptsApi, type PurchaseOrderRead } from '../api/orderingApi';
import { MAX_LINES } from '../constants/procurement';
import {
  createReceiptSchema,
  type ReceiptLineValues,
  type ReceiptValues,
} from '../schemas/receiptSchema';
import {
  comingOf,
  RECEIPT_API_FIELDS,
  receiptField,
  receiptLine,
  startReceipt,
  toReceiptBody,
} from '../utils/receiptValues';
import { useLeftProblem } from './useLeftProblem';
import { AFTER_RECEIPT_CHANGE } from './useProcurementQueries';
import { useProcurementText } from './useProcurementText';

/** Writing down what of an order came (D-170): counted, or scanned, and put into bins. */
export function useReceiptForm(order: PurchaseOrderRead) {
  const { t } = useTranslation();
  const toast = useToast();
  const text = useProcurementText();
  const today = useToday();
  const sources = useStockSources();
  // As it was when the form opened: receiving it changes what is expected.
  const [coming] = useState(() => comingOf(order, text.what));
  const explain = useLeftProblem('procurement.receipts.onlyLeft');
  const receive = useStepUpMutation(
    (values: ReceiptValues, headers) =>
      withRenamedFields(
        goodsReceiptsApi.create(toReceiptBody(order.id, values), headers),
        receiptField(values),
        explain,
      ),
    AFTER_RECEIPT_CHANGE,
  );
  const { form, formError, submitWith, unsaved } = useApiForm<ReceiptValues>({
    schema: createReceiptSchema,
    defaultValues: startReceipt(order, coming, today),
    apiFields: RECEIPT_API_FIELDS,
  });
  const { control, setValue, getValues } = form;
  const warehouseId = useWatch({ control, name: 'warehouse_id' });
  const lines = useFormLines<ReceiptValues, ReceiptLineValues>(control, {
    emptyLine: () => receiptLine(null),
    max: MAX_LINES,
    // Each thing that is expected is there from the start, to be opened.
    isStarted: ({ item }) => item !== null,
  });
  const scan = useProductScan((product) => {
    const found = lines.rows.find(({ line }) => line.item?.product_id === product.id);
    if (found) found.open();
    else toast(t('procurement.receipts.notOrdered', { product: text.named(product) }));
  });
  const save = submitWith(async (values) => {
    const receipt = await receive.mutateAsync(values);
    toast(t('procurement.receipts.done'));
    router.replace({ pathname: ROUTES.goodsReceipt, params: { goodsReceiptId: receipt.id } });
  }, isStepUpCancelled);
  return {
    control,
    setValue,
    today,
    coming,
    lines,
    scan,
    warehouseId,
    warehouses: sources.warehouses,
    warehouseLabel: order.warehouse ? text.named(order.warehouse) : undefined,
    bins: sources.bins(warehouseId),
    /** A bin is one warehouse's. */
    onWarehouse: () => {
      setValue('location_id', null);
      getValues('lines').forEach((_, index) => setValue(`lines.${index}.location_id`, null));
    },
    screen: { onSave: () => void save(), saving: receive.isPending, unsaved, formError },
  };
}
export type ReceiptFormState = ReturnType<typeof useReceiptForm>;
