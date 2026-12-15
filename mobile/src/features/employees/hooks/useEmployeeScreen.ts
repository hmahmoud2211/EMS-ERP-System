import { useLocalSearchParams } from 'expo-router';
import { useTranslation } from 'react-i18next';

import { useFormatters, useLocalizedName } from '@/localization';
import { usePermissions } from '@/permissions';

import { useEmployeeActions } from './useEmployeeActions';
import { directory, employees } from './useEmployeeQueries';

/**
 * One employee (SCREEN_INVENTORY §2): the full record for HR (`employees.view`), the directory's
 * basic fields for everyone else (`employees.directory.view`).
 */
export function useEmployeeScreen() {
  const { t } = useTranslation();
  const name = useLocalizedName();
  const format = useFormatters();
  const { can } = usePermissions();
  const { employeeId = '' } = useLocalSearchParams<{ employeeId: string }>();
  const hr = can('employees.view');
  const allowed = hr || can('employees.directory.view');
  const record = employees.useOne(employeeId, hr);
  const entry = directory.useOne(employeeId, allowed && !hr);
  const basic = record.data ?? entry.data;
  const full = record.data;
  const title = basic ? name(basic.full_name_en, basic.full_name_ar) : '';
  const actions = useEmployeeActions(employeeId, full, title);
  const yesNo = (on: boolean) => t(on ? 'employees.detail.yes' : 'employees.detail.no');
  return {
    allowed,
    query: hr ? record : entry,
    actions,
    employee: basic && {
      title,
      email: basic.work_email,
      phone: basic.work_phone,
      department: name(basic.department.name_en, basic.department.name_ar),
      position:
        basic.job_position && name(basic.job_position.title_en, basic.job_position.title_ar),
    },
    record: full && {
      code: full.employee_code,
      status: full.status,
      joinedOn: full.joined_on,
      branch: name(full.branch.name_en, full.branch.name_ar),
      team: full.team && name(full.team.name_en, full.team.name_ar),
      manager: full.manager && name(full.manager.full_name_en, full.manager.full_name_ar),
      head: yesNo(full.is_department_head),
      lead: yesNo(full.is_team_lead),
      joined: format.calendarDate(full.joined_on),
      ended: full.left_on && format.calendarDate(full.left_on),
      account: t(full.user_id ? 'employees.detail.linked' : 'employees.detail.notLinked'),
    },
  };
}
