import { useTranslation } from 'react-i18next';

import { ActionBar, AppButton, AppText, DataList, ListItem, ScreenContainer } from '@/components';

import { useSessionsScreen } from '../hooks/useSessionsScreen';

export function SessionsScreen() {
  const { t } = useTranslation();
  const screen = useSessionsScreen();
  return (
    <ScreenContainer
      title={t('security.sessions.title')}
      footer={
        screen.hasOthers && (
          <ActionBar>
            <AppButton
              label={t('security.sessions.endOthers')}
              onPress={screen.endOthers}
              loading={screen.endingOthers}
              variant="destructive"
            />
          </ActionBar>
        )
      }
    >
      <DataList
        query={screen.query}
        header={<AppText tone="secondary">{t('security.sessions.intro')}</AppText>}
        keyExtractor={(session) => session.id}
        renderItem={(session) => {
          const row = screen.row(session);
          return (
            <ListItem
              title={row.title}
              subtitle={row.subtitle}
              icon={row.icon}
              onPress={row.onPress}
              accessibilityHint={row.onPress && t('security.sessions.endHint')}
            />
          );
        }}
        twoLine
      />
    </ScreenContainer>
  );
}
