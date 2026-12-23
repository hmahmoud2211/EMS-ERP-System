import { router } from 'expo-router';
import { useTranslation } from 'react-i18next';
import { Share } from 'react-native';

import { ROUTES } from '@/config/routes';
import { useFileImport } from '@/hooks/useFileImport';
import { useFormatters } from '@/localization';
import { usePermissions } from '@/permissions';

import { type CustomerImportCheck, customerImportsApi } from '../api/importsApi';
import {
  CONTACT_COLUMNS,
  CUSTOMER_COLUMNS,
  type CustomerColumn,
  REQUIRED_COLUMNS,
} from '../constants/importColumns';
import { customers } from './useCrmQueries';

/** A file of customers and their contacts (Q-013, D-132): checked as soon as it is there, and
 * imported only once nothing is wrong with it. */
export function useImportCustomersScreen() {
  const { t } = useTranslation();
  const format = useFormatters();
  const { can } = usePermissions();
  const counts = (found: CustomerImportCheck) => ({
    customers: format.number(found.customers),
    contacts: format.number(found.contacts),
  });
  const file = useFileImport({
    name: 'customer-import',
    api: customerImportsApi,
    hasProblems: 'crm.import_has_problems',
    refresh: [customers.keys.all],
    confirm: (found) => ({
      title: t('crm.import.confirmTitle'),
      message: t('crm.import.confirmMessage', counts(found)),
      confirmLabel: t('imports.run'),
    }),
    done: t('crm.import.done'),
    onDone: () => router.replace(ROUTES.customers),
  });
  return {
    screen: {
      title: t('crm.import.title'),
      allowed: can('crm.create'),
      onSave: file.start,
      saveLabel: t('imports.run'),
      readOnly: !file.ready,
      saving: file.sending,
      // Nothing typed is lost with the file, which is on the device.
      unsaved: false,
    },
    control: file.control,
    check: file.check,
    ready: (found: CustomerImportCheck) => t('crm.import.counts', counts(found)),
    columns: {
      message: t('crm.import.prepareMessage'),
      groups: [
        { columns: CUSTOMER_COLUMNS },
        { title: t('crm.import.contactColumns'), columns: CONTACT_COLUMNS },
      ],
      required: REQUIRED_COLUMNS,
      describe: (column: CustomerColumn) => t(`crm.import.columns.${column}`),
      /** To send to a computer: pasted into a sheet, each heading is in a cell of its own. */
      onShare: () => {
        void Share.share({ message: [...CUSTOMER_COLUMNS, ...CONTACT_COLUMNS].join('\t') });
      },
    },
  };
}
