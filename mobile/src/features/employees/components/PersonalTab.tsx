import { useQuery } from '@tanstack/react-query';
import { router } from 'expo-router';
import { useTranslation } from 'react-i18next';

import { QueryState } from '@/components';
import { ROUTES } from '@/config/routes';
import { usePermissions } from '@/permissions';

import { bankAccountsQuery, personalQuery } from '../hooks/useProfileQueries';
import { useReveal } from '../hooks/useReveal';
import { partLinks } from '../utils/partLinks';
import { BankAccountsSection } from './BankAccountsSection';
import { EmergencyContactsSection } from './EmergencyContactsSection';
import { PersonalDetailsCard } from './PersonalDetailsCard';
import { RevealSheet } from './RevealSheet';

/** An employee's restricted details and emergency contacts (`employees.personal_details.view`). */
function DetailsAndContacts({ employeeId }: { employeeId: string }) {
  const { t } = useTranslation();
  const { can } = usePermissions();
  const reveal = useReveal(employeeId);
  const query = useQuery(personalQuery(employeeId));
  if (!query.data) return <QueryState query={query} />;
  const manage = can('employees.personal_details.manage');
  return (
    <>
      <PersonalDetailsCard
        details={query.data.details}
        edit={
          manage
            ? {
                label: t('employees.personal.edit'),
                onPress: () =>
                  router.push({ pathname: ROUTES.personalDetails, params: { employeeId } }),
              }
            : undefined
        }
        onReveal={can('employees.national_id.view') ? reveal.nationalId : undefined}
      />
      <EmergencyContactsSection
        contacts={query.data.contacts}
        {...partLinks(employeeId, 'emergencyContacts', manage)}
      />
      <RevealSheet {...reveal.sheet} />
    </>
  );
}

/** Where they are paid (`employees.bank_accounts.view`, which shows a number in full too). */
function BankAccounts({ employeeId }: { employeeId: string }) {
  const { can } = usePermissions();
  const reveal = useReveal(employeeId);
  const query = useQuery(bankAccountsQuery(employeeId));
  if (!query.data) return <QueryState query={query} />;
  return (
    <>
      <BankAccountsSection
        accounts={query.data}
        onReveal={reveal.number}
        {...partLinks(employeeId, 'bankAccounts', can('employees.bank_accounts.manage'))}
      />
      <RevealSheet {...reveal.sheet} />
    </>
  );
}

/** What is most private of an employee, each part behind its own permission. */
export function PersonalTab({ employeeId }: { employeeId: string }) {
  const { can } = usePermissions();
  return (
    <>
      {can('employees.personal_details.view') && <DetailsAndContacts employeeId={employeeId} />}
      {can('employees.bank_accounts.view') && <BankAccounts employeeId={employeeId} />}
    </>
  );
}
