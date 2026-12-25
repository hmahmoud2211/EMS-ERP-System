import { useLocalSearchParams } from 'expo-router';
import { useTranslation } from 'react-i18next';

import { useToast } from '@/components';
import { ROUTES } from '@/config/routes';
import { isStepUpCancelled } from '@/hooks/useStepUp';
import { useStepUpMutation } from '@/hooks/useStepUpMutation';
import { joinDetails } from '@/localization';
import { goBack } from '@/navigation/goBack';
import { usePermissions } from '@/permissions';
import { withRenamedFields } from '@/validation/renameApiFields';
import { useApiForm } from '@/validation/useApiForm';

import { supplierInvoicesApi } from '../api/invoicesApi';
import { SPREAD_BASES } from '../constants/procurement';
import { createSpreadSchema, type SpreadValues } from '../schemas/invoiceSchema';
import {
  AFTER_RECEIPT_CHANGE,
  goodsReceipts,
  MANAGE_INVOICES,
  supplierInvoices,
  VIEW,
} from './useProcurementQueries';
import { useProcurementText } from './useProcurementText';

const receiptsField = (name: string) => (name.startsWith('goods_receipt_ids') ? 'receipts' : name);

/** Spreading an invoice's freight, customs, and other charges over the goods they were paid for
 * (D-171): what is still in stock is worth that much more. */
export function useSpreadChargesScreen() {
  const { t } = useTranslation();
  const toast = useToast();
  const text = useProcurementText();
  const { can } = usePermissions();
  const { supplierInvoiceId = '' } = useLocalSearchParams<{ supplierInvoiceId: string }>();
  const allowed = can(MANAGE_INVOICES) && can(VIEW);
  const query = supplierInvoices.useOne(supplierInvoiceId, allowed);
  const invoice = query.data;
  const spread = useStepUpMutation(
    (body: { version: number; goods_receipt_ids: string[]; basis: string }, headers) =>
      withRenamedFields(
        supplierInvoicesApi.act(supplierInvoiceId, 'spread-charges', body, headers),
        receiptsField,
      ),
    AFTER_RECEIPT_CHANGE,
  );
  const { form, formError, submitWith, unsaved } = useApiForm<SpreadValues>({
    schema: createSpreadSchema,
    defaultValues: { receipts: [], basis: 'value' },
    apiFields: ['receipts', 'basis'],
  });
  const save = submitWith(async ({ receipts, basis }) => {
    if (!invoice) return;
    const ids = receipts.map(({ id }) => id);
    await spread.mutateAsync({ version: invoice.version, goods_receipt_ids: ids, basis });
    toast(t('procurement.invoices.landed.done'));
    goBack(ROUTES.supplierInvoices);
  }, isStepUpCancelled);
  const order = invoice?.purchase_order;
  return {
    control: form.control,
    charges: invoice?.charges ?? [],
    amount: (value: string) => text.amount(value, invoice?.total.currency ?? ''),
    /** The order's, or, of an invoice for none, such as a customs broker's, any. */
    receipts: goodsReceipts.source(
      (receipt) => ({
        id: receipt.id,
        label: receipt.number,
        description: joinDetails([text.named(receipt.supplier), text.day(receipt.received_on)]),
      }),
      order ? { purchase_order_id: order.id } : {},
    ),
    bases: SPREAD_BASES.map((value) => ({
      value,
      label: t(`procurement.invoices.landed.by.${value}`),
    })),
    screen: {
      title: t('procurement.invoices.actions.spread'),
      allowed,
      loading: invoice ? null : query,
      onSave: () => void save(),
      saveLabel: t('procurement.invoices.landed.save'),
      saving: spread.isPending,
      unsaved,
      formError,
    },
  };
}
