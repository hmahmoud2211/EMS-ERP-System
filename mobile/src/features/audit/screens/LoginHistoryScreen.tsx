import { useTranslation } from 'react-i18next';

import { ListItem, ListScreen } from '@/components';

import { useLoginHistoryScreen } from '../hooks/useLoginHistoryScreen';

/** Who signed in, and who failed to, newest first. */
export function LoginHistoryScreen() {
  const { t } = useTranslation();
  const screen = useLoginHistoryScreen();
  return (
    <ListScreen
      title={t('audit.logins.title')}
      allowed={screen.allowed}
      query={screen.query}
      keyExtractor={(event) => event.id}
      renderItem={(event) => {
        const row = screen.row(event);
        return (
          <ListItem
            title={row.title}
            subtitle={row.subtitle}
            icon={row.failed ? 'alert-circle-outline' : 'login'}
          />
        );
      }}
      empty={{ title: t('audit.logins.empty'), icon: 'login' }}
      twoLine
    />
  );
}
