import { useTranslation } from 'react-i18next';

import {
  AccessDeniedScreen,
  AppTabs,
  AppText,
  EmptyState,
  QueryState,
  ScreenContainer,
} from '@/components';

import { BankAccountsSection } from '../components/BankAccountsSection';
import { CareerSections } from '../components/CareerSections';
import { ContractsSection } from '../components/ContractsSection';
import { EmergencyContactsSection } from '../components/EmergencyContactsSection';
import { EmployeeHeader } from '../components/EmployeeHeader';
import { EmployeeRecordCards } from '../components/EmployeeRecordCards';
import { PersonalDetailsCard } from '../components/PersonalDetailsCard';
import { useOwnEmploymentScreen } from '../hooks/useOwnEmploymentScreen';

/** The user's own employee record, in the same tabs HR sees: `/profile/employment`. */
export function OwnEmploymentScreen() {
  const { t } = useTranslation();
  const { allowed, query, none, profile, ...screen } = useOwnEmploymentScreen();
  const { tab, tabs, setTab } = screen.tabs;
  const title = t('employees.own.title');
  if (!allowed) return <AccessDeniedScreen title={title} />;
  if (!profile) {
    return (
      <ScreenContainer title={title}>
        {none ? (
          <EmptyState
            icon="badge-account-horizontal-outline"
            title={t('employees.own.noneTitle')}
            message={t('employees.own.noneMessage')}
          />
        ) : (
          <QueryState query={query} />
        )}
      </ScreenContainer>
    );
  }
  return (
    <ScreenContainer scroll scrollKey={tab} title={title}>
      <EmployeeHeader employee={profile.text} record={profile.record} />
      <AppTabs tabs={tabs} value={tab} onChange={setTab} />
      {tab === 'record' && <EmployeeRecordCards employee={profile.text} record={profile.record} />}
      {tab === 'contracts' && <ContractsSection contracts={profile.contracts} />}
      {tab === 'personal' && (
        <>
          <PersonalDetailsCard
            details={profile.personal_details}
            edit={screen.editContactDetails}
          />
          <EmergencyContactsSection contacts={profile.emergency_contacts} {...screen.contacts} />
          <BankAccountsSection accounts={profile.bank_accounts} />
        </>
      )}
      {tab === 'career' && <CareerSections career={profile} />}
      <AppText variant="caption" tone="secondary">
        {t('employees.own.hrOnly')}
      </AppText>
    </ScreenContainer>
  );
}
