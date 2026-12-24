import { router } from 'expo-router';
import { useCallback, useMemo } from 'react';
import { useTranslation } from 'react-i18next';

import { ROUTES } from '@/config/routes';
import { useCurrencyOptions } from '@/features/settings';
import type { ActionHeaders } from '@/hooks/useActionKey';
import { useRecordForm } from '@/hooks/useRecordForm';
import { useSameName } from '@/hooks/useSameName';

import { type SupplierRead, suppliersApi } from '../api/suppliersApi';
import { createSupplierSchema, type SupplierValues } from '../schemas/supplierSchemas';
import {
  EMPTY_SUPPLIER,
  type SupplierBody,
  toSupplierBody,
  toSupplierValues,
} from '../utils/supplierValues';
import { AFTER_SUPPLIER_CHANGE, MANAGE_SUPPLIERS, suppliers } from './useProcurementQueries';
import { useProcurementSources } from './useProcurementSources';
import { useProcurementText } from './useProcurementText';

const FIELDS = Object.keys(EMPTY_SUPPLIER) as (keyof SupplierValues)[];

/** A new supplier opens in the form's place; an edited one is under it already. */
function afterSave(supplier: SupplierRead, created: boolean) {
  if (!created && router.canGoBack()) router.back();
  else router.replace({ pathname: ROUTES.supplier, params: { supplierId: supplier.id } });
}

/** A new supplier, or one's details. Another of the same name is asked about first (D-166). */
export function useSupplierFormScreen() {
  const { t } = useTranslation();
  const { named } = useProcurementText();
  const sources = useProcurementSources();
  const question = useCallback(
    (number: string) => ({
      title: t('procurement.suppliers.sameTitle'),
      message: t('procurement.suppliers.sameMessage', { number }),
      confirmLabel: t('procurement.suppliers.sameConfirm'),
    }),
    [t],
  );
  const keep = useSameName({ code: 'procurement.supplier_exists', question });
  const { form, screen } = useRecordForm({
    param: 'supplierId',
    permissions: { create: MANAGE_SUPPLIERS, update: MANAGE_SUPPLIERS },
    useRecord: suppliers.useOne,
    send: {
      create: (body: SupplierBody, headers?: ActionHeaders) =>
        keep((allow, keys) => suppliersApi.create({ ...body, ...allow }, keys), headers),
      update: (id, body: SupplierBody & { version: number }) =>
        keep((allow) => suppliersApi.update(id, { ...body, ...allow })),
    },
    refresh: AFTER_SUPPLIER_CHANGE,
    schema: createSupplierSchema,
    empty: EMPTY_SUPPLIER,
    toValues: useMemo(() => toSupplierValues(named), [named]),
    toBody: toSupplierBody,
    apiFields: FIELDS,
    titles: {
      create: 'procurement.suppliers.new',
      update: 'procurement.suppliers.edit',
      created: 'records.done.created',
      saved: 'records.done.saved',
    },
    onSaved: afterSave,
  });
  const currencies = useCurrencyOptions(screen.allowed) ?? [];
  return {
    screen,
    fields: {
      control: form.control,
      categories: sources.categories,
      currencies: [{ value: '', label: t('procurement.suppliers.noCurrency') }, ...currencies],
    },
  };
}
export type SupplierFieldsProps = ReturnType<typeof useSupplierFormScreen>['fields'];
