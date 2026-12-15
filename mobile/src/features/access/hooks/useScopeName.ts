import { useTranslation } from 'react-i18next';

import { branches, departments } from '@/features/organizations';
import { useLocalizedName } from '@/localization';

import type { AssignmentScope } from '../api/accessApi';

/**
 * Where an assignment applies, by name: the branch or department is read when the viewer may
 * see it; otherwise, and for a project, the kind of place shows instead.
 */
export function useScopeName(type: AssignmentScope, id: string | null): string {
  const { t } = useTranslation();
  const name = useLocalizedName();
  const branch = branches.useOne(id ?? '', type === 'branch' && id !== null);
  const department = departments.useOne(id ?? '', type === 'department' && id !== null);
  const record = type === 'branch' ? branch.data : type === 'department' ? department.data : null;
  if (!record) return t(`access.assignments.places.${type}`);
  return record.name_en || record.name_ar ? name(record.name_en, record.name_ar) : record.code;
}
