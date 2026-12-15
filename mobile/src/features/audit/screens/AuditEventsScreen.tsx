import { useTranslation } from 'react-i18next';
import { View } from 'react-native';

import { AppButton, ListItem, ListScreen, NoticeCard } from '@/components';
import { createStyles } from '@/theme';

import { useAuditEventsScreen } from '../hooks/useAuditEventsScreen';

/** What happened, newest first; an event opens with what it changed. */
export function AuditEventsScreen() {
  const { t } = useTranslation();
  const styles = useStyles();
  const screen = useAuditEventsScreen();
  const { verify } = screen;
  return (
    <ListScreen
      title={t('audit.events.title')}
      allowed={screen.allowed}
      query={screen.query}
      header={
        verify ? (
          <View style={styles.header}>
            <AppButton
              label={t('audit.events.verify')}
              icon="shield-check-outline"
              variant="secondary"
              onPress={verify.run}
              loading={verify.running}
            />
            {verify.result && <NoticeCard {...verify.result} />}
          </View>
        ) : undefined
      }
      keyExtractor={(event) => event.id}
      renderItem={(event) => {
        const row = screen.row(event);
        return <ListItem title={row.title} subtitle={row.subtitle} onPress={row.open} />;
      }}
      empty={{ title: t('audit.events.empty'), icon: 'history' }}
      twoLine
    />
  );
}

const useStyles = createStyles(({ spacing }) => ({
  header: { gap: spacing.md },
}));
