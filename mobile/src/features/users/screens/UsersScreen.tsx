import { useTranslation } from 'react-i18next';

import {
  AccessDeniedScreen,
  ActionBar,
  AppButton,
  DataList,
  ListItem,
  ScreenContainer,
} from '@/components';

import { UserStateBadge } from '../components/UserStateBadge';
import { useUsersScreen } from '../hooks/useUsersScreen';

export function UsersScreen() {
  const { t } = useTranslation();
  const screen = useUsersScreen();
  const title = t('users.title');
  if (!screen.allowed) return <AccessDeniedScreen title={title} />;
  return (
    <ScreenContainer
      title={title}
      footer={
        screen.create && (
          <ActionBar>
            <AppButton label={t('users.new')} icon="plus" onPress={screen.create} />
          </ActionBar>
        )
      }
    >
      <DataList
        query={screen.query}
        search={screen.search}
        searchLabel={t('users.search')}
        keyExtractor={(user) => user.id}
        renderItem={(user) => {
          const row = screen.row(user);
          return (
            <ListItem
              title={row.title}
              subtitle={row.subtitle}
              trailing={row.state && <UserStateBadge state={row.state} />}
              accessibilityLabel={row.accessibilityLabel}
              onPress={row.open}
            />
          );
        }}
        empty={{ title: t('users.empty'), icon: 'account-multiple-outline' }}
        twoLine
      />
    </ScreenContainer>
  );
}
