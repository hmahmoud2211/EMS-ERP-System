import { useTranslation } from 'react-i18next';

import { ROUTES } from '@/config/routes';
import { useImportScreen } from '@/hooks/useImportScreen';
import { useFormatters } from '@/localization';
import { usePermissions } from '@/permissions';

import { type SupplierImportCheck, supplierImportsApi } from '../api/importsApi';
import {
  CONTACT_COLUMNS,
  REQUIRED_COLUMNS,
  SUPPLIER_COLUMNS,
  SUPPLIER_IMPORT,
  type SupplierColumn,
} from '../constants/importColumns';
import { MANAGE_SUPPLIERS, suppliers } from './useProcurementQueries';

/** A file of suppliers and their contacts (Q-013, D-174). */
export function useImportSuppliersScreen() {
  const { t } = useTranslation();
  const format = useFormatters();
  const { can } = usePermissions();
  const counts = (found: SupplierImportCheck) => ({
    suppliers: format.number(found.suppliers),
    contacts: format.number(found.contacts),
  });
  return useImportScreen({
    name: 'supplier-import',
    api: supplierImportsApi,
    hasProblems: 'procurement.import_has_problems',
    purpose: SUPPLIER_IMPORT,
    allowed: can(MANAGE_SUPPLIERS),
    refresh: [suppliers.keys.all],
    list: ROUTES.suppliers,
    texts: {
      title: t('procurement.import.title'),
      intro: t('procurement.import.intro'),
      prepare: t('procurement.import.prepareMessage'),
      advice: t('procurement.import.problemsMessage'),
      confirmTitle: t('procurement.import.confirmTitle'),
      done: t('procurement.import.done'),
    },
    counts: (found) => t('procurement.import.counts', counts(found)),
    confirmMessage: (found) => t('procurement.import.confirmMessage', counts(found)),
    groups: [
      { columns: SUPPLIER_COLUMNS },
      { title: t('procurement.import.contactColumns'), columns: CONTACT_COLUMNS },
    ],
    required: REQUIRED_COLUMNS,
    describe: (column: SupplierColumn) => t(`procurement.import.columns.${column}`),
  });
}
