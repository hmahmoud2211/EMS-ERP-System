import { router } from 'expo-router';
import { useTranslation } from 'react-i18next';

import {
  AccessDeniedState,
  ActionBar,
  AppButton,
  AppTabs,
  AppText,
  ScreenContainer,
} from '@/components';
import { ROUTES } from '@/config/routes';

import { AllApprovalsList } from '../components/AllApprovalsList';
import { ApprovalInboxList } from '../components/ApprovalInboxList';
import { MyRequestsList } from '../components/MyRequestsList';
import { useRequestsScreen } from '../hooks/useRequestsScreen';

const LISTS = { mine: MyRequestsList, inbox: ApprovalInboxList, all: AllApprovalsList };

/** The Requests tab: what the user asked for, and what others ask of them. */
export function RequestsScreen() {
  const { t } = useTranslation();
  const { tabs, view, setView } = useRequestsScreen();
  if (view === null) {
    return (
      <ScreenContainer inTabs centered>
        <AccessDeniedState />
      </ScreenContainer>
    );
  }
  const List = LISTS[view];
  return (
    <ScreenContainer
      inTabs
      footer={
        view === 'mine' && (
          <ActionBar>
            <AppButton
              label={t('approvals.new')}
              icon="plus"
              onPress={() => router.push(ROUTES.requestCatalog)}
            />
          </ActionBar>
        )
      }
    >
      <AppText variant="headline" accessibilityRole="header">
        {t('nav.tabs.requests')}
      </AppText>
      {tabs.length > 1 && <AppTabs tabs={tabs} value={view} onChange={setView} />}
      <List />
    </ScreenContainer>
  );
}
