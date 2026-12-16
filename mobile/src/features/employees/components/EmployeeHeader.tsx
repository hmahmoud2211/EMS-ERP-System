import { IdentityHeader } from '@/components';

import type { EmployeeRecordText, EmployeeText } from '../hooks/useDescribeEmployee';
import { EmployeeStatusBadge } from './EmployeeStatusBadge';

export interface EmployeeHeaderProps {
  employee: EmployeeText;
  /** With the full record: the code, and the status. */
  record?: EmployeeRecordText;
}

/** The top of an employee's page: their photo, name, and code or email. */
export function EmployeeHeader({ employee, record }: EmployeeHeaderProps) {
  return (
    <IdentityHeader
      name={employee.title}
      photoId={employee.photoId}
      detail={record?.code ?? employee.email ?? ''}
    >
      {record && <EmployeeStatusBadge status={record.status} />}
    </IdentityHeader>
  );
}
