import { useTranslation } from 'react-i18next';

import {
  AccessDeniedScreen,
  ActionBar,
  AppButton,
  AppText,
  DataList,
  ScreenContainer,
} from '@/components';

import { AssignmentRow } from '../components/AssignmentRow';
import { AssignRoleSheet } from '../components/AssignRoleSheet';
import { useUserRolesScreen } from '../hooks/useUserRolesScreen';

/** An account's roles here: where each applies, and giving or removing one. */
export function UserRolesScreen() {
  const { t } = useTranslation();
  const screen = useUserRolesScreen();
  const { assign } = screen;
  const title = t('access.assignments.title');
  if (!screen.allowed) return <AccessDeniedScreen title={title} />;
  return (
    <ScreenContainer
      title={title}
      footer={
        assign && (
          <ActionBar>
            <AppButton label={t('access.assignments.assign')} icon="plus" onPress={assign.open} />
          </ActionBar>
        )
      }
    >
      <DataList
        query={screen.query}
        header={screen.person ? <AppText tone="secondary">{screen.person}</AppText> : undefined}
        keyExtractor={(assignment) => assignment.id}
        renderItem={(assignment) => <AssignmentRow {...screen.row(assignment)} />}
        empty={{
          title: t('access.assignments.empty'),
          message: t('access.assignments.emptyMessage'),
          icon: 'shield-key-outline',
        }}
        twoLine
      />
      {assign && (
        <AssignRoleSheet visible={assign.visible} onClose={assign.close} onAssign={assign.submit} />
      )}
    </ScreenContainer>
  );
}
