import type { AppIconName } from '@/components';
import type { TranslationKey } from '@/localization';

import type { ProjectPriority, ProjectStatus } from '../api/projectsApi';

/** Those that change no more, nor do their members, as the API has them (D-135). */
export const OVER: readonly ProjectStatus[] = ['closed', 'cancelled'];

/** What becomes of a project that asks for a day or a reason. Resuming asks for neither. */
export type ProjectStep = 'start' | 'hold' | 'complete' | 'close' | 'cancel';
export const PROJECT_STEPS: readonly ProjectStep[] = [
  'start',
  'hold',
  'complete',
  'close',
  'cancel',
];

/** How a step of a project or of a task reads, and what its form asks for. */
export interface StepLook {
  label: TranslationKey;
  icon: AppIconName;
  done: TranslationKey;
  /** What it means, over its form. */
  about?: TranslationKey;
  /** The label of its day, for one that has a day. */
  day?: TranslationKey;
  /** The label of its reason, for one that says why. */
  reason?: TranslationKey;
}

export const STEP_LOOKS: Record<ProjectStep, StepLook> = {
  start: {
    label: 'projects.actions.start',
    icon: 'play-circle-outline',
    done: 'projects.done.started',
    about: 'projects.steps.start',
    day: 'projects.fields.startedOn',
  },
  hold: {
    label: 'projects.actions.hold',
    icon: 'pause-circle-outline',
    done: 'projects.done.held',
    about: 'projects.steps.hold',
    reason: 'projects.fields.reason',
  },
  complete: {
    label: 'projects.actions.complete',
    icon: 'check-all',
    done: 'projects.done.completed',
    about: 'projects.steps.complete',
    day: 'projects.fields.completedOn',
  },
  close: {
    label: 'projects.actions.close',
    icon: 'archive-outline',
    done: 'projects.done.closed',
    about: 'projects.steps.close',
    day: 'projects.fields.closedOn',
  },
  cancel: {
    label: 'projects.actions.cancel',
    icon: 'cancel',
    done: 'projects.done.cancelled',
    about: 'projects.steps.cancel',
    day: 'projects.fields.cancelledOn',
    reason: 'projects.fields.reason',
  },
};

const NEXT: Record<ProjectStatus, readonly ProjectStep[]> = {
  planning: ['start', 'cancel'],
  active: ['complete', 'hold', 'cancel'],
  on_hold: ['cancel'],
  completed: ['close'],
  closed: [],
  cancelled: [],
};

/** The steps that a project in this status may take next. */
export const stepsAfter = (status: ProjectStatus): readonly ProjectStep[] => NEXT[status];

export const PRIORITY_LABELS: Record<ProjectPriority, TranslationKey> = {
  low: 'projects.priorities.low',
  normal: 'projects.priorities.normal',
  high: 'projects.priorities.high',
  urgent: 'projects.priorities.urgent',
};
export const PRIORITIES = ['low', 'normal', 'high', 'urgent'] as const;
