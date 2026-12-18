import { useTranslation } from 'react-i18next';

import { AccessDeniedScreen, ActionList, AppTabs, QueryState, ScreenContainer } from '@/components';
import { RecordDocuments } from '@/features/documents';

import { BusinessTab } from '../components/BusinessTab';
import { ContactsTab } from '../components/ContactsTab';
import { CustomerDetails } from '../components/CustomerDetails';
import { CustomerHeader } from '../components/CustomerHeader';
import { RecordActivities } from '../components/RecordActivities';
import { CRM_RECORD_TYPES } from '../constants/recordTypes';
import { useCustomerScreen } from '../hooks/useCustomerScreen';

/** A customer: its details and documents, the people to talk to, its business, and what was said and planned. */
export function CustomerScreen() {
  const { t } = useTranslation();
  const { allowed, query, customer, title, tabs, actions } = useCustomerScreen();
  if (!allowed) return <AccessDeniedScreen title={title} />;
  if (!customer) {
    return (
      <ScreenContainer title={title}>
        <QueryState query={query} />
      </ScreenContainer>
    );
  }
  return (
    <ScreenContainer scroll scrollKey={tabs.value} title={title} named>
      <CustomerHeader customer={customer} name={title} />
      <AppTabs {...tabs} />
      {tabs.value === 'details' && (
        <>
          <CustomerDetails customer={customer} />
          <RecordDocuments
            record={{
              type: CRM_RECORD_TYPES.customer,
              id: customer.id,
              canChange: customer.can_update,
            }}
          />
          <ActionList title={t('actions.title')} items={actions} />
        </>
      )}
      {tabs.value === 'contacts' && <ContactsTab customer={customer} />}
      {tabs.value === 'business' && <BusinessTab customer={customer} />}
      {tabs.value === 'activities' && (
        <RecordActivities record={{ customerId: customer.id }} names />
      )}
    </ScreenContainer>
  );
}
