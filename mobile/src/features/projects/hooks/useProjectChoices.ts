import { useOwnerChoice } from '@/features/crm';
import { useBranchSource, useDepartmentSource } from '@/features/organizations';

import type { ProjectRead } from '../api/projectsApi';
import { PRIORITIES } from '../constants/projectLooks';
import { useCategorySource } from './useProjectSources';
import { useProjectText } from './useProjectText';

/** What the fields of a project choose from (`ProjectFields`), with what an existing one has
 * chosen already. */
export function useProjectChoices(permission: string, project?: ProjectRead) {
  const text = useProjectText();
  return {
    category: { source: useCategorySource(), valueLabel: text.coded(project?.category) },
    department: { source: useDepartmentSource(), valueLabel: text.coded(project?.department) },
    branch: { source: useBranchSource(), valueLabel: text.coded(project?.branch) },
    manager: useOwnerChoice(permission, project?.manager),
    priorities: PRIORITIES.map((value) => ({ value, label: text.priority(value) })),
  };
}
