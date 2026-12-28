import type { SelectOption } from '@/components';
import { useLifecycleLabel } from '@/hooks/useLifecycleLabel';

import type { TaskStatus } from '../api/planApi';
import { ON_BOARD } from '../constants/taskLooks';

const ALL: readonly TaskStatus[] = [...ON_BOARD, 'cancelled'];

/** What a list of tasks can be narrowed to. */
export function useTaskStatuses(): SelectOption[] {
  const label = useLifecycleLabel();
  return ALL.map((value) => ({ value, label: label(value) }));
}
