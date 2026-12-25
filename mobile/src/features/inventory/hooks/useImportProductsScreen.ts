import { useTranslation } from 'react-i18next';

import { ROUTES } from '@/config/routes';
import { useImportScreen } from '@/hooks/useImportScreen';
import { useFormatters } from '@/localization';
import { usePermissions } from '@/permissions';

import { type ProductImportCheck, productImportsApi } from '../api/importsApi';
import {
  PRODUCT_COLUMNS,
  PRODUCT_IMPORT,
  type ProductColumn,
  REQUIRED_COLUMNS,
} from '../constants/importColumns';
import { MANAGE, products } from './useCatalogueQueries';

/** A file of products (Q-013, D-174). */
export function useImportProductsScreen() {
  const { t } = useTranslation();
  const format = useFormatters();
  const { can } = usePermissions();
  const counts = (found: ProductImportCheck) => ({ products: format.number(found.products) });
  return useImportScreen({
    name: 'product-import',
    api: productImportsApi,
    hasProblems: 'inventory.import_has_problems',
    purpose: PRODUCT_IMPORT,
    allowed: can(MANAGE),
    refresh: [products.keys.all],
    list: ROUTES.products,
    texts: {
      title: t('inventory.import.title'),
      intro: t('inventory.import.intro'),
      prepare: t('inventory.import.prepareMessage'),
      advice: t('inventory.import.problemsMessage'),
      confirmTitle: t('inventory.import.confirmTitle'),
      done: t('inventory.import.done'),
    },
    counts: (found) => t('inventory.import.counts', counts(found)),
    confirmMessage: (found) => t('inventory.import.confirmMessage', counts(found)),
    groups: [{ columns: PRODUCT_COLUMNS }],
    required: REQUIRED_COLUMNS,
    describe: (column: ProductColumn) => t(`inventory.import.columns.${column}`),
  });
}
