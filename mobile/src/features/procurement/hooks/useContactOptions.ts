import { useTranslation } from 'react-i18next';

import { useSupplierContactsQuery } from './useProcurementQueries';

/** Whom to talk to at a supplier, to choose from: nobody in particular first. */
export function useContactOptions(supplierId: string | null) {
  const { t } = useTranslation();
  const contacts = useSupplierContactsQuery(supplierId).data ?? [];
  return [
    { value: '', label: t('procurement.rfqs.ask.anyone') },
    ...contacts
      .filter(({ active }) => active)
      .map(({ id, name, job_title: job }) => ({
        value: id,
        label: name,
        description: job ?? undefined,
      })),
  ];
}
