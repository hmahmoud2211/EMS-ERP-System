import { router } from 'expo-router';
import { useTranslation } from 'react-i18next';

import { AccessDeniedState, AppTabs, IconButton, ScreenContainer } from '@/components';
import { ROUTES } from '@/config/routes';
import { ActivityHeader } from '@/navigation/ActivityHeader';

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
  const create = view === 'mine' && (
    <IconButton
      icon="plus"
      variant="surface"
      label={t('approvals.new')}
      onPress={() => router.push(ROUTES.requestCatalog)}
    />
  );
  return (
    <ScreenContainer inTabs header={<ActivityHeader tab="requests" actions={create} />}>
      {tabs.length > 1 && <AppTabs tabs={tabs} value={view} onChange={setView} />}
      <List />
    </ScreenContainer>
  );
}
