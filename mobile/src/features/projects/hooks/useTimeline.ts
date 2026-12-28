import { router } from 'expo-router';
import { useMemo, useState } from 'react';
import { useTranslation } from 'react-i18next';

import { wholeListQuery } from '@/api';
import { ROUTES } from '@/config/routes';
import { lifecycleLook } from '@/constants/lifecycle';
import { useToday } from '@/hooks/useToday';
import { joinDetails } from '@/localization';

import { ON_BOARD } from '../constants/taskLooks';
import { placeIn, spanOf, type TimelineRow, timelineRows } from '../utils/timeline';
import { tasks, useMilestonesQuery, usePartsQuery } from './usePlanQueries';
import { useProjectText } from './useProjectText';
import { useTaskText } from './useTaskText';

/**
 * A project's plan over time, one level of its structure at a time: a part opens what is in it.
 * It is read only: days change on the task's form (SCREEN_INVENTORY §6). Subtasks and cancelled
 * tasks are left out.
 */
export function useTimeline(projectId: string) {
  const { t } = useTranslation();
  const text = useProjectText();
  const taskText = useTaskText();
  const today = useToday();
  const [partId, setPartId] = useState<string | null>(null);
  const planned = tasks.useAll(true, {
    project_id: projectId,
    parent_id__isnull: true,
    status: ON_BOARD,
  });
  const structure = usePartsQuery(projectId);
  const milestones = useMilestonesQuery(projectId);
  const goals = milestones.data;
  const parts = structure.data;
  const ready = planned.data && parts && goals;
  const rows = useMemo(
    () =>
      planned.data && parts && goals ? timelineRows(parts, planned.data, goals.items, partId) : [],
    [planned.data, parts, goals, partId],
  );
  const whole = useMemo(() => spanOf(rows.map(({ span }) => span)), [rows]);
  const open = parts?.find(({ id }) => id === partId) ?? null;
  // The one that failed, or that is still on its way, speaks for all three.
  const waiting = [planned, structure, milestones].find(({ isSuccess }) => !isSuccess) ?? planned;
  const look = (row: TimelineRow) => {
    if (row.kind === 'part') {
      return {
        title: `${row.part.code} ${row.part.name}`,
        tone: 'accent' as const,
        press: () => setPartId(row.id),
      };
    }
    if (row.kind === 'milestone') {
      const { milestone } = row;
      const reached = milestone.reached_on !== null;
      return {
        title: t('projects.timeline.milestone', { name: milestone.name }),
        tone: milestone.overdue ? 'danger' : reached ? 'success' : 'warning',
        press: null,
      } as const;
    }
    const { task } = row;
    return {
      title: task.title,
      tone: task.overdue ? ('danger' as const) : lifecycleLook(task.status).tone,
      press: () => router.push({ pathname: ROUTES.projectTask, params: { taskId: row.id } }),
    };
  };
  const days = ({ from, to }: { from: string; to: string }) =>
    from === to
      ? text.day(from)
      : t('projects.timeline.days', { from: text.day(from), to: text.day(to) });
  return {
    query: {
      ...wholeListQuery(waiting, rows),
      isPending: !ready && waiting.isPending,
      refetch: () => Promise.all([planned.refetch(), structure.refetch(), milestones.refetch()]),
    },
    row: (row: TimelineRow) => ({
      ...look(row),
      days:
        joinDetails([
          row.span ? days(row.span) : t('projects.timeline.noDays'),
          row.kind === 'task' && taskText.people(row.task),
        ]) ?? '',
      place: row.span && whole ? placeIn(row.span, whole) : null,
      today:
        whole && today >= whole.from && today <= whole.to
          ? placeIn({ from: today, to: today }, whole).start
          : null,
    }),
    /** What the whole width stands for. */
    whole: whole && days(whole),
    /** The part whose content shows, and the way out of it. */
    part: open && {
      name: `${open.code} ${open.name}`,
      onBack: () => setPartId(open.parent_id),
    },
  };
}
export type TimelineRowLook = ReturnType<ReturnType<typeof useTimeline>['row']>;
