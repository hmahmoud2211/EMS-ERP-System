import { useTranslation } from 'react-i18next';

import { StatusBadge, type StatusBadgeProps } from '@/components';

import type { EmployeeStatus } from '../api/employeesApi';

type Tone = NonNullable<StatusBadgeProps['tone']>;

// Active is good news; suspended needs attention; an employee who left is just history.
function toneOf(status: EmployeeStatus): Tone {
  if (status === 'active') return 'success';
  return status === 'suspended' ? 'warning' : 'neutral';
}

export interface EmployeeStatusBadgeProps {
  status: EmployeeStatus;
}

/** An employee's status (`EmployeeStatus`), as a label and a tone. */
export function EmployeeStatusBadge({ status }: EmployeeStatusBadgeProps) {
  const { t } = useTranslation();
  return <StatusBadge label={t(`employees.status.${status}`)} tone={toneOf(status)} />;
}
