import { useTranslation } from 'react-i18next';
import { View } from 'react-native';

import { AppButton, AppCard, StatusBadge } from '@/components';
import { createStyles } from '@/theme';

import type { AttendeeResponse } from '../api/calendarApi';
import type { EventAnswer } from '../hooks/useEventActions';
import { RESPONSE_LOOKS } from '../utils/eventLooks';

export interface InvitationCardProps {
  response: AttendeeResponse;
  sending: boolean;
  answer: (response: EventAnswer) => void;
}

/** The user's invitation to an event: their answer so far, and the other one to change it to. */
export function InvitationCard({ response, sending, answer }: InvitationCardProps) {
  const { t } = useTranslation();
  const styles = useStyles();
  return (
    <AppCard title={t('calendar.invitation')}>
      {response !== 'pending' && (
        <StatusBadge label={t(`calendar.responses.${response}`)} {...RESPONSE_LOOKS[response]} />
      )}
      <View style={styles.row}>
        {response !== 'declined' && (
          <AppButton
            label={t('calendar.decline')}
            onPress={() => answer('declined')}
            variant="secondary"
            disabled={sending}
          />
        )}
        {response !== 'accepted' && (
          <AppButton
            label={t('calendar.accept')}
            onPress={() => answer('accepted')}
            disabled={sending}
          />
        )}
      </View>
    </AppCard>
  );
}

const useStyles = createStyles(({ spacing }) => ({
  row: { flexDirection: 'row', flexWrap: 'wrap', gap: spacing.sm },
}));
