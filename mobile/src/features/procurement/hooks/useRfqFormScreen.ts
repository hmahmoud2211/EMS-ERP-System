import { router, useLocalSearchParams } from 'expo-router';
import { useEffect, useMemo } from 'react';
import { useWatch } from 'react-hook-form';

import { ROUTES } from '@/config/routes';
import type { ActionHeaders } from '@/hooks/useActionKey';
import { useRecordForm } from '@/hooks/useRecordForm';
import { usePermissions } from '@/permissions';

import { type RfqRead, rfqsApi } from '../api/purchasingApi';
import { createRfqSchema, type RfqValues } from '../schemas/requestSchemas';
import { type RfqBody, toRfqBody, toRfqValues } from '../utils/requestValues';
import { AFTER_RFQ_CHANGE, MANAGE_RFQS, purchaseRequests, rfqs } from './useProcurementQueries';
import { useProcurementSources } from './useProcurementSources';
import { useProcurementText } from './useProcurementText';

const FIELDS = [
  ...(['purchase_request_id', 'title', 'respond_by'] as const),
  ...(['notes', 'request_line_ids', 'suppliers'] as const),
];

/** A new one opens in the form's place, to be sent; an edited one is under it. */
function afterSave(rfq: RfqRead, created: boolean) {
  if (!created && router.canGoBack()) router.back();
  else router.replace({ pathname: ROUTES.rfq, params: { rfqId: rfq.id } });
}

/** Asking suppliers to quote for what an approved purchase request needs (D-168), all of it or
 * some lines. Once the suppliers have it, only their last day changes. */
export function useRfqFormScreen() {
  const text = useProcurementText();
  const { can } = usePermissions();
  const { purchaseRequestId, rfqId = '' } = useLocalSearchParams<{
    purchaseRequestId?: string;
    rfqId?: string;
  }>();
  const sent = rfqs.useOne(rfqId, can(MANAGE_RFQS)).data?.status === 'sent';
  const { form, record, editing, screen } = useRecordForm({
    param: 'rfqId',
    permissions: { create: MANAGE_RFQS, update: MANAGE_RFQS },
    useRecord: rfqs.useOne,
    send: {
      create: ({ day, changes, of }: RfqBody, headers?: ActionHeaders) =>
        rfqsApi.create({ ...of, ...changes, ...day }, headers),
      update: (id, { day, changes, version }: RfqBody & { version: number }) =>
        rfqsApi.update(id, { ...day, ...(sent ? {} : changes), version }),
    },
    refresh: AFTER_RFQ_CHANGE,
    schema: createRfqSchema,
    empty: useMemo(
      (): RfqValues => ({
        purchase_request_id: purchaseRequestId ?? null,
        title: '',
        respond_by: null,
        notes: '',
        request_line_ids: [],
        suppliers: [],
      }),
      [purchaseRequestId],
    ),
    toValues: toRfqValues,
    toBody: toRfqBody,
    apiFields: FIELDS,
    titles: {
      create: 'procurement.rfqs.new',
      update: 'procurement.rfqs.edit',
      created: 'records.done.created',
      saved: 'records.done.saved',
    },
    onSaved: afterSave,
  });
  const { control, setValue, getFieldState } = form;
  const requestId = useWatch({ control, name: 'purchase_request_id' }) ?? '';
  const request = purchaseRequests.useOne(requestId, screen.allowed && requestId !== '').data;
  const sources = useProcurementSources();
  // A new one starts as its purchase request says: the same title, and all of its lines.
  useEffect(() => {
    if (editing || !request) return;
    if (!getFieldState('title').isDirty) setValue('title', request.title);
    setValue(
      'request_line_ids',
      request.lines.map(({ id }) => id),
    );
  }, [editing, request, setValue, getFieldState]);
  const lines =
    request?.lines ?? record?.lines.map((line) => ({ ...line, id: line.request_line_id }));
  return {
    screen,
    fields: {
      control,
      editing,
      sent,
      requests: sources.approvedRequests,
      requestLabel: request?.title ?? record?.purchase_request.title,
      suppliers: sources.suppliers,
      lines: (lines ?? []).map((line) => ({
        value: line.id,
        label: text.what(line),
        description: text.quantity(line.quantity, line.unit),
      })),
    },
  };
}
export type RfqFieldsProps = ReturnType<typeof useRfqFormScreen>['fields'];
