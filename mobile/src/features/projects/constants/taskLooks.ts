import type { StepLook } from './projectLooks';
import type { TaskStatus } from '../api/planApi';

/** Those that change no more, nor may be added to, as the API has them (D-136). */
export const FINISHED: readonly TaskStatus[] = ['done', 'cancelled'];

/** What is left to do, and the board's columns: a cancelled task has none. */
export const OPEN = ['todo', 'in_progress', 'blocked'] as const satisfies readonly TaskStatus[];
export const ON_BOARD = [...OPEN, 'done'] as const satisfies readonly TaskStatus[];

/** How a task moves on. `unblock` and `reopen` ask for nothing. */
export type TaskStep = 'start' | 'unblock' | 'complete' | 'block' | 'reopen' | 'cancel';
export const TASK_STEPS: readonly TaskStep[] = [
  'start',
  'unblock',
  'complete',
  'block',
  'reopen',
  'cancel',
];

export const TASK_STEP_LOOKS: Record<TaskStep, StepLook> = {
  start: {
    label: 'projects.tasks.actions.start',
    icon: 'play-circle-outline',
    done: 'projects.tasks.done.started',
    about: 'projects.tasks.steps.start',
    day: 'projects.fields.startedOn',
  },
  unblock: {
    label: 'projects.tasks.actions.unblock',
    icon: 'play-circle-outline',
    done: 'projects.tasks.done.unblocked',
  },
  complete: {
    label: 'projects.tasks.actions.complete',
    icon: 'check-all',
    done: 'projects.tasks.done.completed',
    about: 'projects.tasks.steps.complete',
    day: 'projects.fields.completedOn',
  },
  block: {
    label: 'projects.tasks.actions.block',
    icon: 'alert-circle-outline',
    done: 'projects.tasks.done.blocked',
    about: 'projects.tasks.steps.block',
    reason: 'projects.tasks.fields.inTheWay',
  },
  reopen: {
    label: 'projects.tasks.actions.reopen',
    icon: 'undo-variant',
    done: 'projects.tasks.done.reopened',
  },
  cancel: {
    label: 'projects.tasks.actions.cancel',
    icon: 'cancel',
    done: 'projects.tasks.done.cancelled',
    about: 'projects.tasks.steps.cancel',
    reason: 'projects.fields.reason',
  },
};

const NEXT: Record<TaskStatus, readonly TaskStep[]> = {
  todo: ['start', 'cancel'],
  in_progress: ['complete', 'block', 'cancel'],
  blocked: ['unblock', 'cancel'],
  done: ['reopen'],
  cancelled: [],
};

/** The steps a task in this status may take. Only whoever plans the project cancels one. */
export const taskStepsAfter = (status: TaskStatus, plans: boolean): readonly TaskStep[] =>
  NEXT[status].filter((step) => plans || step !== 'cancel');

/** Whether a step has a form of its own, for a day or a reason. */
export const asksFirst = (step: TaskStep) =>
  Boolean(TASK_STEP_LOOKS[step].day ?? TASK_STEP_LOOKS[step].reason);
