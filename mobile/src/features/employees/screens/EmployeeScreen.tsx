import { useTranslation } from 'react-i18next';

import { AccessDeniedScreen, ActionList, AppTabs, QueryState, ScreenContainer } from '@/components';

import { CareerTab } from '../components/CareerTab';
import { ContractsTab } from '../components/ContractsTab';
import { EmployeeHeader } from '../components/EmployeeHeader';
import { EmployeeRecordCards } from '../components/EmployeeRecordCards';
import { EndEmploymentSheet } from '../components/EndEmploymentSheet';
import { PersonalTab } from '../components/PersonalTab';
import { useEmployeeScreen } from '../hooks/useEmployeeScreen';

/** An employee: contact, placement, and HR's actions, then a tab for each part of the HR record
 * the user may see. */
export function EmployeeScreen() {
  const { t } = useTranslation();
  const screen = useEmployeeScreen();
  const { employee, record, actions, employeeId } = screen;
  const { tab, tabs, setTab } = screen.tabs;
  const title = employee?.title ?? t('modules.employees.title');
  if (!screen.allowed) return <AccessDeniedScreen title={title} />;
  if (!employee) {
    return (
      <ScreenContainer title={title}>
        <QueryState query={screen.query} />
      </ScreenContainer>
    );
  }
  return (
    <ScreenContainer scroll scrollKey={tab} title={title} named>
      <EmployeeHeader employee={employee} record={record} />
      {tabs.length > 1 && <AppTabs tabs={tabs} value={tab} onChange={setTab} />}
      {tab === 'record' && (
        <>
          <EmployeeRecordCards employee={employee} record={record} />
          <ActionList title={t('actions.title')} items={actions.items} />
        </>
      )}
      {tab === 'contracts' && <ContractsTab employeeId={employeeId} />}
      {tab === 'personal' && <PersonalTab employeeId={employeeId} />}
      {tab === 'career' && <CareerTab employeeId={employeeId} />}
      {record && actions.end && (
        <EndEmploymentSheet
          name={employee.title}
          joinedOn={record.joinedOn}
          visible={actions.end.visible}
          onClose={actions.end.close}
          onEnd={actions.end.submit}
        />
      )}
    </ScreenContainer>
  );
}
