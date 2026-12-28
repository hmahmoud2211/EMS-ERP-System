import type { Control } from 'react-hook-form';
import { useTranslation } from 'react-i18next';

import { FormRecordPicker } from '@/components';
import { useBranchSource, useDepartmentSource } from '@/features/organizations';
import { useProjectSource } from '@/features/projects';

import type { AssignRoleValues } from '../schemas/assignRoleSchema';

export interface PlacePickerProps {
  control: Control<AssignRoleValues>;
  place: AssignRoleValues['scope_type'];
}

/** The branch, department, or project a role applies to; the whole organization needs none. */
export function PlacePicker({ control, place }: PlacePickerProps) {
  const { t } = useTranslation();
  const branches = useBranchSource();
  const departments = useDepartmentSource();
  const projects = useProjectSource();
  if (place === 'organization') return null;
  const field = {
    control,
    name: 'scope_id',
    label: t(`access.assignments.${place}`),
    required: true,
  } as const;
  if (place === 'branch') return <FormRecordPicker {...field} source={branches} />;
  if (place === 'department') return <FormRecordPicker {...field} source={departments} />;
  return <FormRecordPicker {...field} source={projects} />;
}
