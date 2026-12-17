import { useTranslation } from 'react-i18next';

import { useContactsQuery } from './useCrmQueries';

/** The contacts of a customer to choose one from, with "Nobody in particular" first. One who has
 * left stays a choice only where they are chosen already. */
export function useContactOptions(customerId: string | null | undefined, chosen: string) {
  const { t } = useTranslation();
  const contacts = useContactsQuery(customerId).data ?? [];
  return [
    { value: '', label: t('crm.contacts.nobody') },
    ...contacts
      .filter(({ id, active }) => active || id === chosen)
      .map(({ id, name, job_title: job }) => ({
        value: id,
        label: name,
        description: job ?? undefined,
      })),
  ];
}
