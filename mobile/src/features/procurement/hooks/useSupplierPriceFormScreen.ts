import { useLocalSearchParams } from 'expo-router';
import { useMemo } from 'react';
import { useTranslation } from 'react-i18next';

import { ROUTES } from '@/config/routes';
import { usePurchasedSources } from '@/features/inventory';
import { useCurrencyOptions } from '@/features/settings';
import type { ActionHeaders } from '@/hooks/useActionKey';
import { useDeleteAction } from '@/hooks/useDeleteAction';
import { useRecordForm } from '@/hooks/useRecordForm';
import { useToday } from '@/hooks/useToday';
import { goBack } from '@/navigation/goBack';

import { supplierPricesApi } from '../api/suppliersApi';
import { createPriceSchema, type PriceValues } from '../schemas/supplierSchemas';
import { EMPTY_PRICE, type PriceBody, toPriceBody, toPriceValues } from '../utils/priceValues';
import { MANAGE_SUPPLIERS, supplierPrices, suppliers } from './useProcurementQueries';
import { useProcurementSources } from './useProcurementSources';
import { useProcurementText } from './useProcurementText';

const FIELDS = Object.keys(EMPTY_PRICE) as (keyof PriceValues)[];

/** What a supplier asks for a product. Whose, of what, and in which currency is chosen once. */
export function useSupplierPriceFormScreen() {
  const { t } = useTranslation();
  const text = useProcurementText();
  const today = useToday();
  const { supplierId } = useLocalSearchParams<{ supplierId?: string }>();
  const { form, record, editing, screen } = useRecordForm({
    param: 'priceId',
    permissions: { create: MANAGE_SUPPLIERS, update: MANAGE_SUPPLIERS },
    useRecord: supplierPrices.useOne,
    send: {
      create: ({ changes, of }: PriceBody, headers?: ActionHeaders) =>
        supplierPricesApi.create({ ...of, ...changes }, headers),
      update: (id, { changes, version }: PriceBody & { version: number }) =>
        supplierPricesApi.update(id, { ...changes, version }),
    },
    refresh: [supplierPrices.keys.all],
    schema: createPriceSchema,
    empty: useMemo(
      () => ({ ...EMPTY_PRICE, supplier_id: supplierId ?? null, valid_from: today }),
      [supplierId, today],
    ),
    toValues: toPriceValues,
    toBody: toPriceBody,
    apiFields: FIELDS,
    titles: {
      create: 'procurement.prices.new',
      update: 'procurement.prices.edit',
      created: 'records.done.created',
      saved: 'records.done.saved',
    },
  });
  const named = suppliers.useOne(supplierId ?? '', screen.allowed && !editing).data;
  const actions = useDeleteAction({
    send: supplierPricesApi.remove,
    refresh: [supplierPrices.keys.all],
    record,
    name: record ? text.named(record.product) : '',
    message: t('procurement.prices.deleteMessage'),
    onDeleted: () => goBack(ROUTES.supplierPrices),
  });
  const supplier = record?.supplier ?? named;
  return {
    screen: { ...screen, actions },
    fields: {
      control: form.control,
      editing,
      suppliers: useProcurementSources().suppliers,
      supplierLabel: supplier && text.named(supplier),
      products: usePurchasedSources().products,
      productLabel: record && text.named(record.product),
      currencies: useCurrencyOptions(screen.allowed) ?? [],
    },
  };
}
export type PriceFieldsProps = ReturnType<typeof useSupplierPriceFormScreen>['fields'];
