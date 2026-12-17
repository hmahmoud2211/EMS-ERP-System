import { useTranslation } from 'react-i18next';
import { ScrollView } from 'react-native';

import { AppText, BottomSheet, ListGroup, ListItem } from '@/components';
import { createStyles } from '@/theme';

import type { ContactRead } from '../api/crmApi';
import { ReachList } from './ReachList';

export interface ContactSheetProps {
  /** Who was tapped; null keeps the sheet closed. */
  contact: ContactRead | null;
  onClose: () => void;
  /** Opens the entry's form, for whoever may change the customer. */
  onEdit?: (contactId: string) => void;
}

/** What to do with a contact: call, write, or change the entry. */
export function ContactSheet({ contact, onClose, onEdit }: ContactSheetProps) {
  const { t } = useTranslation();
  const styles = useStyles();
  const silent = contact && !contact.mobile && !contact.phone && !contact.email;
  return (
    <BottomSheet visible={contact !== null} onClose={onClose} title={contact?.name ?? ''}>
      <ScrollView contentContainerStyle={styles.body}>
        {contact?.job_title ? <AppText tone="secondary">{contact.job_title}</AppText> : null}
        {contact && <ReachList who={contact} />}
        {silent && <AppText tone="secondary">{t('crm.reach.none')}</AppText>}
        {contact && onEdit && (
          <ListGroup>
            <ListItem
              title={t('crm.contacts.edit')}
              icon="pencil-outline"
              onPress={() => onEdit(contact.id)}
            />
          </ListGroup>
        )}
      </ScrollView>
    </BottomSheet>
  );
}

const useStyles = createStyles(({ spacing }) => ({
  body: { gap: spacing.md, paddingHorizontal: spacing.lg, paddingBottom: spacing.lg },
}));
