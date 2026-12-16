import { useTranslation } from 'react-i18next';

import { useFormatters, useLocalizedName } from '@/localization';

import type { DirectoryEntry, EmployeeRead } from '../api/employeesApi';

/**
 * An employee as their page shows them: what the directory has of everybody, and what only the
 * full record has.
 */
export function useDescribeEmployee() {
  const { t } = useTranslation();
  const name = useLocalizedName();
  const format = useFormatters();
  const yesNo = (on: boolean) => t(on ? 'values.yes' : 'values.no');
  return {
    employee: (entry: DirectoryEntry | EmployeeRead) => ({
      title: name(entry.full_name_en, entry.full_name_ar),
      photoId: entry.photo_file_id,
      email: entry.work_email,
      phone: entry.work_phone,
      department: name(entry.department.name_en, entry.department.name_ar),
      position:
        entry.job_position && name(entry.job_position.title_en, entry.job_position.title_ar),
    }),
    record: (full: EmployeeRead) => ({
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
    }),
  };
}

type Describe = ReturnType<typeof useDescribeEmployee>;
export type EmployeeText = ReturnType<Describe['employee']>;
export type EmployeeRecordText = ReturnType<Describe['record']>;
