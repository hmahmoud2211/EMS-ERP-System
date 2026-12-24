import { router } from 'expo-router';
import { useTranslation } from 'react-i18next';

import { ROUTES } from '@/config/routes';
import { useRecordList } from '@/hooks/useRecordList';
import { useRecordTree } from '@/hooks/useRecordTree';
import { joinDetails, useFormatters, useLocalizedName } from '@/localization';
import { usePermissions } from '@/permissions';
import type { TreeRow } from '@/utils/recordTree';

import type { CategoryRead, ManufacturerRead, UnitRead } from '../api/catalogueApi';
import { categories, MANAGE, manufacturers, units } from './useCatalogueQueries';

/** The categories as an outline, searched on the device. */
export function useCategoriesScreen() {
  const { t } = useTranslation();
  const name = useLocalizedName();
  const allowed = usePermissions().can(MANAGE);
  const tree = useRecordTree(categories.useAll(allowed), (category) => category.parent_id);
  return {
    allowed,
    search: tree.search,
    query: tree.query,
    row: ({ item, depth, hasChildren, expanded }: TreeRow<CategoryRead>) => ({
      title: name(item.name_en, item.name_ar),
      subtitle: item.code,
      inactive: item.status === 'inactive',
      depth,
      expanded,
      toggle: hasChildren ? () => tree.toggle(item.id) : undefined,
      open: () =>
        router.push({ pathname: ROUTES.productCategory, params: { categoryId: item.id } }),
    }),
    create: {
      label: t('inventory.categories.new'),
      onPress: () => router.push(ROUTES.newProductCategory),
    },
  };
}

/** Who makes the products. */
export function useManufacturersScreen() {
  const name = useLocalizedName();
  return useRecordList<ManufacturerRead>({
    view: MANAGE,
    useList: manufacturers.useList,
    describe: (item) => ({
      title: name(item.name_en, item.name_ar),
      subtitle: joinDetails([item.code, item.country_code]),
      inactive: item.status === 'inactive',
    }),
    open: { permission: MANAGE, route: ROUTES.manufacturer, param: 'manufacturerId' },
    create: {
      permission: MANAGE,
      route: ROUTES.newManufacturer,
      label: 'inventory.manufacturers.new',
    },
  });
}

/** What products are counted in, and how finely. */
export function useUnitsScreen() {
  const { t } = useTranslation();
  const name = useLocalizedName();
  const format = useFormatters();
  const counted = (count: number) =>
    count === 0
      ? t('inventory.units.whole')
      : t('inventory.units.decimals', { number: format.number(count) });
  return useRecordList<UnitRead>({
    view: MANAGE,
    useList: units.useList,
    describe: (item) => ({
      title: name(item.name_en, item.name_ar),
      subtitle: joinDetails([item.code, counted(item.decimal_places)]),
      inactive: item.status === 'inactive',
    }),
    open: { permission: MANAGE, route: ROUTES.unit, param: 'unitId' },
    create: { permission: MANAGE, route: ROUTES.newUnit, label: 'inventory.units.new' },
  });
}
