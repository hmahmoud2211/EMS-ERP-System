import type { MilestoneRead, PartRead, TaskListItem } from '../api/planApi';

/** From one calendar date to another, both within it. */
export interface Span {
  from: string;
  to: string;
}

export type TimelineRow =
  | { kind: 'part'; id: string; part: PartRead; span: Span | null }
  | { kind: 'task'; id: string; task: TaskListItem; span: Span | null }
  | { kind: 'milestone'; id: string; milestone: MilestoneRead; span: Span };

type PlannedTask = Pick<TaskListItem, 'starts_on' | 'due_on'>;

const DAY = 24 * 60 * 60 * 1000;
const daysFrom = (from: string, to: string) =>
  Math.round((Date.parse(to) - Date.parse(from)) / DAY);

/** When a task is planned for. One with a single day stands on it; one with none, nowhere. */
export function taskSpan({ starts_on: start, due_on: due }: PlannedTask): Span | null {
  const from = start ?? due;
  const to = due ?? start;
  return from && to ? { from, to } : null;
}

/** The least span that holds all of these. */
export function spanOf(spans: readonly (Span | null)[]): Span | null {
  const known = spans.filter((span) => span !== null);
  const [first] = known;
  if (!first) return null;
  return known.reduce(
    (all, { from, to }) => ({
      from: from < all.from ? from : all.from,
      to: to > all.to ? to : all.to,
    }),
    first,
  );
}

/**
 * One level of a project's plan (SCREEN_INVENTORY §6): the parts under `partId`, each from the
 * first to the last day of the tasks anywhere in it, then the tasks of that part itself; at the
 * top, the tasks in no part, and the milestones.
 */
export function timelineRows(
  parts: readonly PartRead[],
  tasks: readonly TaskListItem[],
  milestones: readonly MilestoneRead[],
  partId: string | null,
): TimelineRow[] {
  const known = new Set(parts.map(({ id }) => id));
  const direct = new Map<string | null, TaskListItem[]>();
  for (const task of tasks) {
    const key = task.element_id !== null && known.has(task.element_id) ? task.element_id : null;
    direct.set(key, [...(direct.get(key) ?? []), task]);
  }
  // Each part comes before those under it, so from the last back every child is known already.
  const spans = new Map<string, Span | null>();
  for (const part of [...parts].reverse()) {
    const below = parts.filter(({ parent_id: parent }) => parent === part.id);
    spans.set(
      part.id,
      spanOf([
        ...(direct.get(part.id) ?? []).map(taskSpan),
        ...below.map(({ id }) => spans.get(id) ?? null),
      ]),
    );
  }
  const top = partId === null ? milestones : [];
  return [
    ...parts
      .filter(({ parent_id: parent }) => parent === partId)
      .map((part) => ({
        kind: 'part' as const,
        id: part.id,
        part,
        span: spans.get(part.id) ?? null,
      })),
    ...(direct.get(partId) ?? []).map((task) => ({
      kind: 'task' as const,
      id: task.id,
      task,
      span: taskSpan(task),
    })),
    ...top.map((milestone) => {
      const day = milestone.reached_on ?? milestone.due_on;
      return {
        kind: 'milestone' as const,
        id: milestone.id,
        milestone,
        span: { from: day, to: day },
      };
    }),
  ];
}

/** Where a span stands within the whole one: its start and its length, as shares from 0 to 1. The
 * last day counts whole. */
export function placeIn(span: Span, whole: Span): { start: number; length: number } {
  const days = daysFrom(whole.from, whole.to) + 1;
  return {
    start: daysFrom(whole.from, span.from) / days,
    length: (daysFrom(span.from, span.to) + 1) / days,
  };
}
