import { useState } from 'react';

import type { RecordOption } from '@/api';
import { useDepartmentSource } from '@/features/organizations';
import { usePermissions } from '@/permissions';

/** One department of those the user sees, for whoever may see the organization's structure. */
export function useDepartmentFilter() {
  const { can } = usePermissions();
  const source = useDepartmentSource();
  const [department, setDepartment] = useState<RecordOption | null>(null);
  return {
    /** Null: nothing to choose from. */
    picker: can('organizations.view')
      ? {
          source,
          value: department?.id ?? null,
          valueLabel: department?.label ?? null,
          onChange: setDepartment,
        }
      : null,
    filters: department ? { department_id: department.id } : {},
    filtered: department !== null,
    clear: () => setDepartment(null),
  };
}
