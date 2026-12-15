import { useTranslation } from 'react-i18next';

import {
  AccessDeniedScreen,
  ActionBar,
  AppButton,
  DataList,
  ListItem,
  ScreenContainer,
} from '@/components';

import { useRolesScreen } from '../hooks/useRolesScreen';

export function RolesScreen() {
  const { t } = useTranslation();
  const screen = useRolesScreen();
  const title = t('access.roles.title');
  if (!screen.allowed) return <AccessDeniedScreen title={title} />;
  return (
    <ScreenContainer
      title={title}
      footer={
        screen.create && (
          <ActionBar>
            <AppButton label={t('access.roles.new')} icon="plus" onPress={screen.create} />
          </ActionBar>
        )
      }
    >
      <DataList
        query={screen.query}
        search={screen.search}
        searchLabel={t('access.roles.search')}
        keyExtractor={(role) => role.id}
        renderItem={(role) => {
          const row = screen.row(role);
          return <ListItem title={row.title} subtitle={row.subtitle} onPress={row.open} />;
        }}
        empty={{ title: t('access.roles.empty'), icon: 'shield-key-outline' }}
        twoLine
      />
    </ScreenContainer>
  );
}
