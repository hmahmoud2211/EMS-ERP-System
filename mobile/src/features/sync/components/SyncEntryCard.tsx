import { useTranslation } from 'react-i18next';
import { View } from 'react-native';

import { AppButton, AppCard, AppText, StatusBadge } from '@/components';
import { useFormatters } from '@/localization';
import type { SyncEntry, SyncState } from '@/offline';
import { createStyles, type StatusTone } from '@/theme';

export interface SyncEntryCardProps {
  entry: SyncEntry;
  online: boolean;
  busy: boolean;
  onSendAgain: () => void;
  onSendMine: () => void;
  onRemove: () => void;
}

const TONES = {
  waiting: 'info',
  conflict: 'warning',
  refused: 'danger',
} as const satisfies Record<SyncState, StatusTone>;

/** One change that hasn't arrived: what it is, why, and what the user can do about it. */
export function SyncEntryCard(props: SyncEntryCardProps) {
  const { entry, online, busy, onSendAgain, onSendMine, onRemove } = props;
  const { t } = useTranslation();
  const format = useFormatters();
  const styles = useStyles();
  const { state, problem } = entry;
  const unavailable = busy || !online;
  return (
    <AppCard>
      <View style={styles.heading}>
        <AppText variant="bodyStrong" accessibilityRole="header" style={styles.title}>
          {t(entry.title)}
        </AppText>
        <StatusBadge label={t(`sync.state.${state}`)} tone={TONES[state]} />
      </View>
      {entry.named && <AppText>{entry.named}</AppText>}
      {entry.about && <AppText>{format.calendarDate(entry.about)}</AppText>}
      <AppText variant="caption" tone="secondary">
        {t('sync.madeAt', { when: format.dateTime(new Date(entry.madeAt).toISOString()) })}
      </AppText>
      {state === 'conflict' && <AppText>{t('sync.conflictMessage')}</AppText>}
      {state === 'refused' && <AppText>{problem?.message ?? t('errors.unexpected')}</AppText>}
      <View style={styles.actions}>
        {state === 'refused' && (
          <AppButton
            label={t('sync.sendAgain')}
            variant="secondary"
            disabled={unavailable}
            onPress={onSendAgain}
          />
        )}
        {state === 'conflict' && (
          <AppButton
            label={t('sync.sendMine')}
            variant="secondary"
            disabled={unavailable}
            onPress={onSendMine}
          />
        )}
        <AppButton
          label={t(state === 'conflict' ? 'sync.keepTheirs' : 'sync.remove')}
          variant="tertiary"
          disabled={busy}
          onPress={onRemove}
        />
      </View>
    </AppCard>
  );
}

const useStyles = createStyles(({ spacing }) => ({
  heading: { flexDirection: 'row', alignItems: 'center', gap: spacing.sm },
  title: { flex: 1 },
  actions: { flexDirection: 'row', flexWrap: 'wrap', gap: spacing.sm },
}));
