import { router } from 'expo-router';
import { useMemo } from 'react';
import { useWatch } from 'react-hook-form';
import { useTranslation } from 'react-i18next';

import { ROUTES } from '@/config/routes';
import { usePurchasedSources } from '@/features/inventory';
import { useDepartmentSource } from '@/features/organizations';
import { useCurrencyChoice } from '@/features/settings';
import type { ActionHeaders } from '@/hooks/useActionKey';
import { useRecordForm } from '@/hooks/useRecordForm';
import { usePermissions } from '@/permissions';

import { type PurchaseRequestRead, purchaseRequestsApi } from '../api/purchasingApi';
import { createPurchaseRequestSchema } from '../schemas/requestSchemas';
import {
  emptyPurchaseRequest,
  type PurchaseRequestBody,
  REQUEST_API_FIELDS,
  toPurchaseRequestBody,
  toPurchaseRequestValues,
} from '../utils/requestValues';
import { AFTER_REQUEST_CHANGE, ASK, purchaseRequests } from './useProcurementQueries';

const send = {
  create: ({ changes, of }: PurchaseRequestBody, headers?: ActionHeaders) =>
    purchaseRequestsApi.create({ ...of, ...changes }, headers),
  update: (id: string, { changes, version }: PurchaseRequestBody & { version: number }) =>
    purchaseRequestsApi.update(id, { ...changes, version }),
};

/** A new request opens in the form's place, to be sent for approval; an edited one is under it. */
function afterSave(request: PurchaseRequestRead, created: boolean) {
  const params = { purchaseRequestId: request.id };
  if (!created && router.canGoBack()) router.back();
  else router.replace({ pathname: ROUTES.purchaseRequest, params });
}

/** Asking for something to be purchased (D-167), or changing what was asked before it is sent for
 * approval or once it came back. What it is for is chosen once. */
export function usePurchaseRequestFormScreen() {
  const { t } = useTranslation();
  // Products and warehouses are the inventory module's to show.
  const seesStock = usePermissions().can('inventory.view');
  const newLine = seesStock ? 'product' : 'described';
  const { form, record, editing, screen } = useRecordForm({
    param: 'purchaseRequestId',
    permissions: { create: ASK, update: ASK },
    useRecord: purchaseRequests.useOne,
    send,
    refresh: AFTER_REQUEST_CHANGE,
    schema: createPurchaseRequestSchema,
    empty: useMemo(() => emptyPurchaseRequest(newLine), [newLine]),
    toValues: toPurchaseRequestValues,
    toBody: toPurchaseRequestBody,
    apiFields: REQUEST_API_FIELDS,
    titles: {
      create: 'procurement.requests.new',
      update: 'procurement.requests.edit',
      created: 'records.done.created',
      saved: 'records.done.saved',
    },
    onSaved: afterSave,
  });
  const { control, setValue } = form;
  const origin = useWatch({ control, name: 'origin' });
  const { warehouses } = usePurchasedSources();
  return {
    screen,
    fields: {
      control,
      setValue,
      editing,
      /** Null once it is made. */
      origin: editing ? null : origin,
      origins: seesStock
        ? (['department', 'warehouse'] as const).map((value) => ({
            value,
            label: t(`procurement.requests.origins.${value}`),
          }))
        : [],
      departments: useDepartmentSource(),
      warehouses,
      currencies: useCurrencyChoice(screen.allowed, record?.currency_code),
      newLine,
    } as const,
  };
}
export type RequestFieldsProps = ReturnType<typeof usePurchaseRequestFormScreen>['fields'];
