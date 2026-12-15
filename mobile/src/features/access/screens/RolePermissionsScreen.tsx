import { useTranslation } from 'react-i18next';

import {
  AccessDeniedScreen,
  ActionBar,
  AppButton,
  AppText,
  EmptyState,
  QueryState,
  ScreenContainer,
  SearchBar,
} from '@/components';

import { PermissionSectionList } from '../components/PermissionSectionList';
import { useRolePermissionsScreen } from '../hooks/useRolePermissionsScreen';

/** Every permission, switched on or off for the role, then saved together. */
export function RolePermissionsScreen() {
  const { t } = useTranslation();
  const screen = useRolePermissionsScreen();
  const { editor } = screen;
  if (!screen.allowed) return <AccessDeniedScreen title={screen.title} />;
  if (!editor) {
    return (
      <ScreenContainer title={screen.title}>
        {screen.loading && <QueryState query={screen.loading} />}
      </ScreenContainer>
    );
  }
  return (
    <ScreenContainer
      title={screen.title}
      footer={
        <ActionBar>
          <AppButton
            label={t('actions.save')}
            onPress={editor.save}
            loading={editor.saving}
            disabled={!editor.changed}
          />
        </ActionBar>
      }
    >
      <PermissionSectionList
        sections={editor.sections}
        reaches={editor.reaches}
        header={
          <>
            <SearchBar
              value={editor.search.value}
              onChangeText={editor.search.onChange}
              placeholder={t('access.editor.search')}
            />
            <AppText tone="secondary">{editor.count}</AppText>
          </>
        }
        empty={
          <EmptyState
            variant="noResults"
            action={{ label: t('actions.clearSearch'), onPress: () => editor.search.onChange('') }}
          />
        }
      />
    </ScreenContainer>
  );
}
