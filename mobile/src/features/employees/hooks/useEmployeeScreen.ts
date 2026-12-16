import { useLocalSearchParams } from 'expo-router';

import { usePermissions } from '@/permissions';

import { useDescribeEmployee } from './useDescribeEmployee';
import { useEmployeeActions } from './useEmployeeActions';
import { directory, employees } from './useEmployeeQueries';
import { useProfileTabs } from './useProfileTabs';

/**
 * One employee (SCREEN_INVENTORY §2, §4): the full record for HR (`employees.view`), the
 * directory's basic fields for everyone else (`employees.directory.view`), and a tab for each
 * part of the HR record the user may see.
 */
export function useEmployeeScreen() {
  const describe = useDescribeEmployee();
  const { can } = usePermissions();
  const { employeeId = '' } = useLocalSearchParams<{ employeeId: string }>();
  const hr = can('employees.view');
  const allowed = hr || can('employees.directory.view');
  const tabs = useProfileTabs({
    record: true,
    contracts: can('employees.contracts.view'),
    personal: can('employees.personal_details.view') || can('employees.bank_accounts.view'),
    career: hr,
  });
  const record = employees.useOne(employeeId, hr);
  const entry = directory.useOne(employeeId, allowed && !hr);
  const basic = record.data ?? entry.data;
  const employee = basic && describe.employee(basic);
  return {
    allowed,
    employeeId,
    tabs,
    query: hr ? record : entry,
    actions: useEmployeeActions(employeeId, record.data, employee?.title ?? ''),
    employee,
    record: record.data && describe.record(record.data),
  };
}
