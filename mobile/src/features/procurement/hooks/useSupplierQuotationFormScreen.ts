import { router, useLocalSearchParams } from 'expo-router';
import { useEffect, useMemo } from 'react';
import { useFormState } from 'react-hook-form';

import { ROUTES } from '@/config/routes';
import { useCurrencyChoice } from '@/features/settings';
import type { ActionHeaders } from '@/hooks/useActionKey';
import { useRecordForm } from '@/hooks/useRecordForm';
import { useToday } from '@/hooks/useToday';
import { usePermissions } from '@/permissions';
import { withRenamedFields } from '@/validation/renameApiFields';

import { type SupplierQuotationRead, supplierQuotationsApi } from '../api/purchasingApi';
import { createQuotationSchema } from '../schemas/quotationSchema';
import {
  emptyQuotation,
  QUOTATION_FIELDS,
  type QuotationBody,
  quotationField,
  toQuotationBody,
  toQuotationValues,
} from '../utils/quotationValues';
import {
  AFTER_RFQ_CHANGE,
  MANAGE_RFQS,
  rfqs,
  SEE_PRICES,
  supplierQuotations,
  suppliers,
} from './useProcurementQueries';
import { useProcurementText } from './useProcurementText';

/** A new one opens in the form's place; an edited one is under it already. */
function afterSave(quotation: SupplierQuotationRead, created: boolean) {
  if (!created && router.canGoBack()) router.back();
  else {
    router.replace({
      pathname: ROUTES.supplierQuotation,
      params: { quotationId: quotation.id },
    });
  }
}

/** Writes down what a supplier quoted (D-168): a price for each line that it quoted, and its terms.
 * It may be corrected until one of the quotations is selected. */
export function useSupplierQuotationFormScreen() {
  const text = useProcurementText();
  const today = useToday();
  const { can } = usePermissions();
  const params = useLocalSearchParams<{
    rfqId?: string;
    supplierId?: string;
    quotationId?: string;
  }>();
  // Whoever writes prices down sees them.
  const sees = can(SEE_PRICES) && can(MANAGE_RFQS);
  const kept = supplierQuotations.useOne(params.quotationId ?? '', sees).data;
  const rfqId = kept?.rfq_id ?? params.rfqId ?? '';
  const supplierId = kept?.supplier.id ?? params.supplierId ?? '';
  const lines = rfqs.useOne(rfqId, sees).data?.lines;
  const supplier = suppliers.useOne(supplierId, sees).data;
  const { form, editing, screen } = useRecordForm({
    param: 'quotationId',
    permissions: { create: MANAGE_RFQS, update: MANAGE_RFQS },
    useRecord: supplierQuotations.useOne,
    send: {
      create: (body: QuotationBody, headers?: ActionHeaders) =>
        withRenamedFields(
          supplierQuotationsApi.create(
            { ...body, rfq_id: rfqId, supplier_id: supplierId },
            headers,
          ),
          quotationField(body),
        ),
      update: (id, body: QuotationBody & { version: number }) =>
        withRenamedFields(supplierQuotationsApi.update(id, body), quotationField(body)),
    },
    refresh: AFTER_RFQ_CHANGE,
    schema: createQuotationSchema,
    empty: useMemo(() => emptyQuotation(today, ''), [today]),
    toValues: toQuotationValues,
    toBody: toQuotationBody,
    apiFields: [
      ...QUOTATION_FIELDS,
      ...(lines ?? []).flatMap(({ id }) => [`prices.${id}`, `line_notes.${id}`] as const),
    ],
    titles: {
      create: 'procurement.quotations.write',
      update: 'procurement.quotations.edit',
      created: 'records.done.created',
      saved: 'records.done.saved',
    },
    onSaved: afterSave,
  });
  const { control, getValues, setValue } = form;
  // A new one is in the supplier's usual currency until another is chosen.
  const usual = editing ? null : supplier?.currency_code;
  useEffect(() => {
    if (usual && getValues('currency_code') === '') setValue('currency_code', usual);
  }, [usual, getValues, setValue]);
  const { errors } = useFormState({ control, name: 'prices' });
  return {
    screen: { ...screen, allowed: screen.allowed && sees },
    supplier: supplier && text.named(supplier),
    fields: {
      control,
      today,
      currencies: useCurrencyChoice(sees, kept?.currency_code ?? usual),
      lines: (lines ?? []).map((line) => ({
        id: line.id,
        what: text.what(line),
        quantity: text.quantity(line.quantity, line.unit),
      })),
      /** That nothing is quoted at all. */
      problem: typeof errors.prices?.message === 'string' ? errors.prices.message : undefined,
    },
  };
}
export type QuotationFieldsProps = ReturnType<typeof useSupplierQuotationFormScreen>['fields'];
