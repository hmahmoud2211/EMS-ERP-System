import { useMemo } from 'react';
import { useTranslation } from 'react-i18next';

import { useFormatters } from '@/localization';
import { plainDecimal } from '@/utils/decimals';

import type { TaskListItem } from '../api/planApi';
import { useProjectText } from './useProjectText';

/** How a task reads: its number, whom it is given to, when it is due, and its hours. */
export function useTaskText() {
  const { t } = useTranslation();
  const format = useFormatters();
  const text = useProjectText();
  return useMemo(
    () => ({
      number: (no: number) => t('projects.tasks.number', { no: format.number(no) }),
      people: ({ assignees }: Pick<TaskListItem, 'assignees'>) =>
        assignees.map((employee) => text.person({ employee })).join(t('app.listSeparator')),
      due: ({ due_on: on, overdue }: Pick<TaskListItem, 'due_on' | 'overdue'>) => {
        const day = text.day(on);
        if (!day) return null;
        return t(overdue ? 'projects.list.late' : 'projects.list.due', { day });
      },
      hours: (value: string | null) =>
        value && t('projects.tasks.hours', { hours: format.decimal(plainDecimal(value)) }),
    }),
    [t, format, text],
  );
}
