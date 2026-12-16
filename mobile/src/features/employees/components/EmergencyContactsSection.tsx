import { useTranslation } from 'react-i18next';

import { ListGroup, ListItem } from '@/components';
import { isolateLtr, joinDetails } from '@/localization';

import type { EmergencyContactRead } from '../api/profileApi';
import type { PartLinks } from '../utils/partLinks';
import { ProfileSection } from './ProfileSection';

export interface EmergencyContactsSectionProps extends PartLinks {
  contacts: readonly EmergencyContactRead[];
}

/** Who to call in an emergency: an employee's, or one's own. */
export function EmergencyContactsSection({
  contacts,
  onAdd,
  onEdit,
}: EmergencyContactsSectionProps) {
  const { t } = useTranslation();
  return (
    <ProfileSection
      title={t('employees.contacts.title')}
      empty={t('employees.contacts.empty')}
      add={onAdd && { label: t('employees.contacts.add'), onPress: onAdd }}
    >
      {contacts.length > 0 && (
        <ListGroup>
          {contacts.map((contact) => (
            <ListItem
              key={contact.id}
              title={contact.name}
              subtitle={t(`employees.relationships.${contact.relationship}`)}
              meta={joinDetails(
                [contact.phone, contact.other_phone].map((phone) => phone && isolateLtr(phone)),
              )}
              onPress={onEdit && (() => onEdit(contact.id))}
            />
          ))}
        </ListGroup>
      )}
    </ProfileSection>
  );
}
