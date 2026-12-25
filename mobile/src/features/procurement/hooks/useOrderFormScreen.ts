import { router, useLocalSearchParams } from 'expo-router';
import { useCallback, useEffect, useMemo } from 'react';
import { useFormState, useWatch } from 'react-hook-form';
import { useTranslation } from 'react-i18next';

import { ROUTES } from '@/config/routes';
import { useCurrencyChoice } from '@/features/settings';
import type { ActionHeaders } from '@/hooks/useActionKey';
import { useRecordForm } from '@/hooks/useRecordForm';
import { usePermissions } from '@/permissions';
import { withRenamedFields } from '@/validation/renameApiFields';

import { type PurchaseOrderRead, purchaseOrdersApi } from '../api/orderingApi';
import { ORDER_APPROVED } from '../constants/procurement';
import { createOrderSchema } from '../schemas/orderSchema';
import {
  emptyOrder,
  linesToOrder,
  ORDER_API_FIELDS,
  type OrderBody,
  orderField,
  toOrderBody,
  toOrderValues,
} from '../utils/orderValues';
import { useLeftProblem } from './useLeftProblem';
import {
  AFTER_ORDER_CHANGE,
  ORDER,
  purchaseOrders,
  purchaseRequests,
  SEE_PRICES,
} from './useProcurementQueries';
import { useOrderFields } from './useOrderFields';

/** A new one opens in the form's place, to be sent for approval; an edited one is under it. */
function afterSave(order: PurchaseOrderRead, created: boolean) {
  if (!created && router.canGoBack()) router.back();
  else router.replace({ pathname: ROUTES.purchaseOrder, params: { purchaseOrderId: order.id } });
}

/** Ordering what an approved purchase request needs, without a quotation, or changing an order
 * until it is approved (D-169). After that only how it comes changes here. */
export function useOrderFormScreen() {
  const { t } = useTranslation();
  // Nobody orders without prices.
  const sees = usePermissions().can(SEE_PRICES);
  const { purchaseRequestId, purchaseOrderId = '' } = useLocalSearchParams<{
    purchaseRequestId?: string;
    purchaseOrderId?: string;
  }>();
  const kept = purchaseOrders.useOne(purchaseOrderId, sees).data;
  const approved = kept !== undefined && ORDER_APPROVED.includes(kept.status);
  // What else its request needs. The form waits for it: arriving later, it would undo what is typed.
  const ofKeptQuery = purchaseRequests.useOne(kept?.purchase_request.id, sees && !approved);
  const ofKept = approved ? undefined : ofKeptQuery.data?.lines;
  const explain = useLeftProblem('procurement.orders.onlyLeft');
  const send = <Sent>(request: Promise<Sent>, body: OrderBody) =>
    withRenamedFields(request, orderField(body), explain);
  const { form, editing, screen } = useRecordForm({
    param: 'purchaseOrderId',
    permissions: { create: ORDER, update: ORDER },
    useRecord: purchaseOrders.useOne,
    send: {
      create: (body: OrderBody, headers?: ActionHeaders) =>
        send(
          purchaseOrdersApi.create({ ...body.of, ...body.changes, ...body.details }, headers),
          body,
        ),
      update: (id, body: OrderBody & { version: number }) => {
        const { details, tracking, changes, version } = body;
        const rest = approved ? tracking : changes;
        return send(purchaseOrdersApi.update(id, { ...details, ...rest, version }), body);
      },
    },
    refresh: AFTER_ORDER_CHANGE,
    schema: createOrderSchema,
    empty: useMemo(() => emptyOrder(purchaseRequestId ?? null), [purchaseRequestId]),
    toValues: useCallback((order: PurchaseOrderRead) => toOrderValues(order, ofKept), [ofKept]),
    toBody: toOrderBody,
    apiFields: ORDER_API_FIELDS,
    titles: {
      create: 'procurement.orders.new',
      update: 'procurement.orders.edit',
      created: 'records.done.created',
      saved: 'records.done.saved',
    },
    onSaved: afterSave,
  });
  const { control, setValue, getFieldState, getValues } = form;
  const requestId = useWatch({ control, name: 'purchase_request_id' }) ?? '';
  // Not a changed order's: it may be in the cache, and would start it over.
  const request = purchaseRequests.useOne(editing ? '' : requestId, screen.allowed && sees).data;
  // A new one starts as its purchase request says: all of its lines, and where to.
  useEffect(() => {
    if (!request) return;
    if (!getFieldState('title').isDirty) setValue('title', request.title);
    if (getValues('currency_code') === '') setValue('currency_code', request.currency_code);
    setValue('warehouse_id', request.warehouse?.id ?? null);
    setValue('lines', linesToOrder(request.lines));
  }, [request, setValue, getFieldState, getValues]);
  const { errors } = useFormState({ control, name: 'lines' });
  const fields = useOrderFields(control, { kept, request, lines: ofKept });
  return {
    screen: {
      ...screen,
      allowed: screen.allowed && sees,
      loading: screen.loading ?? (kept && !approved && !ofKept ? ofKeptQuery : null),
    },
    approved,
    fields: {
      ...fields,
      control,
      editing,
      currencies: useCurrencyChoice(screen.allowed && !editing, request?.currency_code),
      onSupplier: () => setValue('contact_id', ''),
      problem: errors.lines?.root?.message ?? errors.lines?.message,
      title: t('procurement.orders.lines'),
    },
  };
}
export type OrderFieldsProps = ReturnType<typeof useOrderFormScreen>['fields'];
