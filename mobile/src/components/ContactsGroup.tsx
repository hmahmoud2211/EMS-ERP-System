import { useState } from 'react';
import { useTranslation } from 'react-i18next';

import type { DataListQuery } from '@/api';
import { joinDetails } from '@/localization';
import type { Contact } from '@/validation/contacts';

import { ContactSheet } from './ContactSheet';
import { ListItem } from './ListItem';
import { RelatedGroup } from './RelatedGroup';
import { StatusBadge } from './StatusBadge';

export interface ContactsGroupProps {
  /** The primary one first, as the API sends them. */
  query: DataListQuery<Contact>;
  /** Opens an empty form, and one's form, for whoever may change them. */
  onAdd?: () => void;
  onEdit?: (contactId: string) => void;
}

/** The people to talk to at a customer or a supplier. A tap offers to call, to write, and to
 * change the entry. */
export function ContactsGroup({ query, onAdd, onEdit }: ContactsGroupProps) {
  const { t } = useTranslation();
  const [open, setOpen] = useState<Contact | null>(null);
  const edit = (contactId: string) => {
    setOpen(null);
    onEdit?.(contactId);
  };
  const badge = (contact: Contact) =>
    contact.is_primary ? t('contacts.primary') : contact.active ? null : t('contacts.left');
  return (
    <>
      <RelatedGroup
        title={t('contacts.title')}
        query={query}
        empty={t('contacts.none')}
        add={onAdd && { label: t('contacts.new'), onPress: onAdd }}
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
        onEdit={onEdit ? edit : undefined}
      />
    </>
  );
}
