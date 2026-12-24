import { useTranslation } from 'react-i18next';

import { ROUTES } from '@/config/routes';
import type { ActionHeaders } from '@/hooks/useActionKey';
import { useFormatters } from '@/localization';
import { useSetUpForm } from '@/hooks/useSetUpForm';

import { unitsApi } from '../api/catalogueApi';
import { MAX_DECIMAL_PLACES } from '../constants/products';
import { createUnitSchema } from '../schemas/setUpSchemas';
import { EMPTY_UNIT, toUnitBody, toUnitValues, type UnitBody } from '../utils/setUpValues';
import { MANAGE, products, units } from './useCatalogueQueries';

/** A new unit of measure, or one's names and status. How finely it is counted never changes. */
export function useUnitFormScreen() {
  const { t } = useTranslation();
  const format = useFormatters();
  const form = useSetUpForm({
    param: 'unitId',
    permission: MANAGE,
    api: unitsApi,
    list: ROUTES.units,
    useRecord: units.useOne,
    send: {
      create: ({ names, ...counted }: UnitBody, headers?: ActionHeaders) =>
        unitsApi.create({ ...names, ...counted }, headers),
      update: (id, { names, version }: UnitBody & { version: number }) =>
        unitsApi.update(id, { ...names, version }),
    },
    refresh: [units.keys.all, products.keys.all],
    schema: createUnitSchema,
    empty: EMPTY_UNIT,
    toValues: toUnitValues,
    toBody: toUnitBody,
    apiFields: ['code', 'name_en', 'name_ar', 'decimal_places'],
    titles: {
      create: 'inventory.units.new',
      update: 'inventory.units.edit',
      created: 'records.done.created',
      saved: 'records.done.saved',
    },
  });
  const places = Array.from({ length: MAX_DECIMAL_PLACES + 1 }, (_, count) => ({
    value: String(count),
    label:
      count === 0
        ? t('inventory.units.whole')
        : t('inventory.units.decimals', { number: format.number(count) }),
  }));
  return { ...form, places };
}
