import { useTranslation } from 'react-i18next';

import { ActionBar, AppButton, AppText, EmptyState, ScreenContainer } from '@/components';

import { SyncEntryCard } from '../components/SyncEntryCard';
import { useSyncScreen } from '../hooks/useSyncScreen';

export function SyncScreen() {
  const { t } = useTranslation();
  const screen = useSyncScreen();
  if (screen.entries.length === 0) {
    return (
      <ScreenContainer title={t('sync.title')} centered>
        <EmptyState
          icon="check-circle-outline"
          title={t('sync.emptyTitle')}
          message={t('sync.emptyMessage')}
        />
      </ScreenContainer>
    );
  }
  return (
    <ScreenContainer
      title={t('sync.title')}
      scroll
      footer={
        screen.canSendNow && (
          <ActionBar>
            <AppButton label={t('sync.sendNow')} onPress={screen.sendNow} loading={screen.busy} />
          </ActionBar>
        )
      }
    >
      <AppText tone="secondary">{t('sync.intro')}</AppText>
      {screen.entries.map((entry) => (
        <SyncEntryCard
          key={entry.id}
          entry={entry}
          online={screen.online}
          busy={screen.busy}
          onSendAgain={() => screen.sendAgain(entry)}
          onSendMine={() => screen.sendMine(entry)}
          onRemove={() => screen.remove(entry)}
        />
      ))}
    </ScreenContainer>
  );
}
