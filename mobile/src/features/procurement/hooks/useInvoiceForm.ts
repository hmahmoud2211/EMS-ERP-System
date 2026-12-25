import { router } from 'expo-router';
import { useCallback, useState } from 'react';
import { useFormState } from 'react-hook-form';
import { useTranslation } from 'react-i18next';

import type { ApiError } from '@/api';
import { useToast } from '@/components';
import { ROUTES } from '@/config/routes';
import { useCurrencyChoice } from '@/features/settings';
import { useFormLines } from '@/hooks/useFormLines';
import { isStepUpCancelled } from '@/hooks/useStepUp';
import { useStepUpMutation } from '@/hooks/useStepUpMutation';
import { useToday } from '@/hooks/useToday';
import { withRenamedFields } from '@/validation/renameApiFields';
import { useApiForm } from '@/validation/useApiForm';

import { supplierInvoicesApi } from '../api/invoicesApi';
import type { PurchaseOrderRead } from '../api/orderingApi';
import { MAX_LINES } from '../constants/procurement';
import {
  type ChargeValues,
  createInvoiceSchema,
  type InvoiceValues,
} from '../schemas/invoiceSchema';
import {
  EMPTY_CHARGE,
  INVOICE_API_FIELDS,
  invoiceField,
  startInvoice,
  toInvoiceBody,
} from '../utils/invoiceValues';
import { AFTER_INVOICE_CHANGE } from './useProcurementQueries';
import { useProcurementSources } from './useProcurementSources';
import { useProcurementText } from './useProcurementText';

type Detail = ApiError['details'][number];

/** Writing down a supplier's invoice as its paper says (D-171): for an order, whose goods and
 * prices it starts with, or for charges alone. It is compared with the order as it is saved. */
export function useInvoiceForm(order: PurchaseOrderRead | null) {
  const { t } = useTranslation();
  const toast = useToast();
  const text = useProcurementText();
  const today = useToday();
  const explain = useCallback(
    ({ field, code, message }: Detail) =>
      field === 'total' && code === 'incorrect' ? t('procurement.invoices.totalProblem') : message,
    [t],
  );
  const enter = useStepUpMutation(
    (values: InvoiceValues, headers) =>
      withRenamedFields(
        supplierInvoicesApi.create(toInvoiceBody(order?.id ?? null, values), headers),
        invoiceField(values),
        explain,
      ),
    AFTER_INVOICE_CHANGE,
  );
  const [start] = useState(() => startInvoice(order, today));
  const { form, formError, submitWith, unsaved } = useApiForm<InvoiceValues>({
    schema: createInvoiceSchema,
    defaultValues: start,
    apiFields: INVOICE_API_FIELDS,
  });
  const { control } = form;
  const { errors } = useFormState({ control, name: 'goods' });
  const charges = useFormLines<InvoiceValues, ChargeValues>(control, {
    emptyLine: () => EMPTY_CHARGE,
    max: MAX_LINES,
    isStarted: ({ kind }) => kind !== null,
  });
  const save = submitWith(async (values) => {
    const invoice = await enter.mutateAsync(values);
    toast(
      t(`procurement.invoices.entered.${invoice.status === 'matched' ? 'matched' : 'exception'}`),
    );
    router.replace({
      pathname: ROUTES.supplierInvoice,
      params: { supplierInvoiceId: invoice.id },
    });
  }, isStepUpCancelled);
  return {
    control,
    today,
    ofOrder: order !== null,
    suppliers: useProcurementSources().suppliers,
    currencies: useCurrencyChoice(order === null, null),
    goods: (order?.lines ?? []).map((line) => ({
      id: line.id,
      what: text.what(line),
      unit: text.unit(line.unit),
      came: text.quantity(line.received_quantity, line.unit),
      ordered: text.quantity(line.quantity, line.unit),
    })),
    goodsProblem: errors.goods?.root?.message ?? errors.goods?.message,
    charges,
    describe: (charge: ChargeValues) => ({
      title: charge.kind
        ? t(`procurement.invoices.charges.${charge.kind}`)
        : t('procurement.invoices.charge'),
      quantity: charge.amount || undefined,
      details: charge.description || undefined,
    }),
    screen: { onSave: () => void save(), saving: enter.isPending, unsaved, formError },
  };
}
export type InvoiceFormState = ReturnType<typeof useInvoiceForm>;
