import { useTranslation } from 'react-i18next';

import { ROUTES } from '@/config/routes';
import { useImportScreen } from '@/hooks/useImportScreen';
import { useFormatters } from '@/localization';
import { usePermissions } from '@/permissions';

import { type CustomerImportCheck, customerImportsApi } from '../api/importsApi';
import {
  CONTACT_COLUMNS,
  CUSTOMER_COLUMNS,
  CUSTOMER_IMPORT,
  type CustomerColumn,
  REQUIRED_COLUMNS,
} from '../constants/importColumns';
import { customers } from './useCrmQueries';

/** A file of customers and their contacts (Q-013, D-132). */
export function useImportCustomersScreen() {
  const { t } = useTranslation();
  const format = useFormatters();
  const { can } = usePermissions();
  const counts = (found: CustomerImportCheck) => ({
    customers: format.number(found.customers),
    contacts: format.number(found.contacts),
  });
  return useImportScreen({
    name: 'customer-import',
    api: customerImportsApi,
    hasProblems: 'crm.import_has_problems',
    purpose: CUSTOMER_IMPORT,
    allowed: can('crm.create'),
    refresh: [customers.keys.all],
    list: ROUTES.customers,
    texts: {
      title: t('crm.import.title'),
      intro: t('crm.import.intro'),
      prepare: t('crm.import.prepareMessage'),
      advice: t('crm.import.problemsMessage'),
      confirmTitle: t('crm.import.confirmTitle'),
      done: t('crm.import.done'),
    },
    counts: (found) => t('crm.import.counts', counts(found)),
    confirmMessage: (found) => t('crm.import.confirmMessage', counts(found)),
    groups: [
      { columns: CUSTOMER_COLUMNS },
      { title: t('crm.import.contactColumns'), columns: CONTACT_COLUMNS },
    ],
    required: REQUIRED_COLUMNS,
    describe: (column: CustomerColumn) => t(`crm.import.columns.${column}`),
  });
}
