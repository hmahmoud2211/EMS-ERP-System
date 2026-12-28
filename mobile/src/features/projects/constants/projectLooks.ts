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

interface StepLook {
  label: TranslationKey;
  icon: AppIconName;
  done: TranslationKey;
  /** The label of its day; a hold has none. */
  day?: TranslationKey;
  /** Whether it says why. */
  reason?: boolean;
}

export const STEP_LOOKS: Record<ProjectStep, StepLook> = {
  start: {
    label: 'projects.actions.start',
    icon: 'play-circle-outline',
    done: 'projects.done.started',
    day: 'projects.fields.startedOn',
  },
  hold: {
    label: 'projects.actions.hold',
    icon: 'pause-circle-outline',
    done: 'projects.done.held',
    reason: true,
  },
  complete: {
    label: 'projects.actions.complete',
    icon: 'check-all',
    done: 'projects.done.completed',
    day: 'projects.fields.completedOn',
  },
  close: {
    label: 'projects.actions.close',
    icon: 'archive-outline',
    done: 'projects.done.closed',
    day: 'projects.fields.closedOn',
  },
  cancel: {
    label: 'projects.actions.cancel',
    icon: 'cancel',
    done: 'projects.done.cancelled',
    day: 'projects.fields.cancelledOn',
    reason: true,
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
