import { router } from 'expo-router';
import { useState } from 'react';
import { useTranslation } from 'react-i18next';

import { wholeListQuery } from '@/api';
import { ListItem, StatusBadge } from '@/components';
import { ROUTES } from '@/config/routes';
import { joinDetails } from '@/localization';

import type { ContactRead, CustomerRead } from '../api/crmApi';
import { useContactsQuery } from '../hooks/useCrmQueries';
import { ContactSheet } from './ContactSheet';
import { RelatedGroup } from './RelatedGroup';

/** The people to talk to at a customer, the primary one first. A tap offers to call, to write,
 * and to change the entry. */
export function ContactsTab({ customer }: { customer: CustomerRead }) {
  const { t } = useTranslation();
  const query = useContactsQuery(customer.id);
  const [open, setOpen] = useState<ContactRead | null>(null);
  const customerId = customer.id;
  const edit = (contactId: string) => {
    setOpen(null);
    router.push({ pathname: ROUTES.customerContact, params: { customerId, contactId } });
  };
  const badge = (contact: ContactRead) =>
    contact.is_primary ? t('crm.contacts.primary') : contact.active ? null : t('crm.contacts.left');
  return (
    <>
      <RelatedGroup
        title={t('crm.contacts.title')}
        query={wholeListQuery(query, query.data ?? [])}
        empty={t('crm.contacts.none')}
        add={
          customer.can_update && {
            label: t('crm.contacts.new'),
            onPress: () =>
              router.push({ pathname: ROUTES.newCustomerContact, params: { customerId } }),
          }
        }
        renderItem={(contact) => {
          const label = badge(contact);
          const subtitle = joinDetails([contact.job_title, contact.mobile ?? contact.phone]);
          return (
            <ListItem
              title={contact.name}
              subtitle={subtitle || undefined}
              person
              trailing={
                label && <StatusBadge label={label} tone={contact.active ? 'success' : 'neutral'} />
              }
              accessibilityLabel={[contact.name, subtitle, label]
                .filter(Boolean)
                .join(t('app.listSeparator'))}
              onPress={() => setOpen(contact)}
            />
          );
        }}
      />
      <ContactSheet
        contact={open}
        onClose={() => setOpen(null)}
        onEdit={customer.can_update ? edit : undefined}
      />
    </>
  );
}
