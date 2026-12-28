import type { TFunction } from 'i18next';
import { z } from 'zod';

import { requiredChoice, requireOrder } from '@/validation/choices';
import { isPositiveDecimal } from '@/validation/decimals';
import { optionalText, requiredText, wholeNumber } from '@/validation/fields';

import { PRIORITIES } from '../constants/projectLooks';

// The API's limits (`app.modules.projects.schemas`), so most mistakes show before sending.
const NAME_MAX = 200;
const DESCRIPTION_MAX = 4000;
const HOURS = { whole: 6, decimals: 2 } as const;
const PARTS_MAX = 500;
const ASSIGNEES_MAX = 20;
const DEPENDENCIES_MAX = 50;

const day = z.string().nullable();
/** A choice where '' stands for none, so that one can be taken back. */
const choice = z.string();

/** `ProjectTaskCreate` and `ProjectTaskUpdate`. */
export function createTaskSchema(t: TFunction) {
  const atMost = (max: number) => t('projects.validation.atMost', { max });
  return z
    .object({
      title: requiredText(t, NAME_MAX),
      element_id: choice,
      priority: z.enum(PRIORITIES),
      assignee_ids: z.array(z.string()).max(ASSIGNEES_MAX, atMost(ASSIGNEES_MAX)),
      starts_on: day,
      due_on: day,
      planned_hours: z
        .string()
        .refine(
          (text) => text.trim() === '' || isPositiveDecimal(text, HOURS),
          t('projects.validation.hours'),
        ),
      depends_on_ids: z
        .array(z.object({ id: z.string(), label: z.string(), description: z.string().optional() }))
        .max(DEPENDENCIES_MAX, atMost(DEPENDENCIES_MAX)),
      description: optionalText(t, DESCRIPTION_MAX),
    })
    .superRefine(requireOrder(t, 'starts_on', ['due_on']));
}
export type TaskValues = z.infer<ReturnType<typeof createTaskSchema>>;

/** `ProjectMilestoneCreate` and `ProjectMilestoneUpdate`. */
export function createMilestoneSchema(t: TFunction) {
  return z.object({
    name: requiredText(t, NAME_MAX),
    due_on: requiredChoice(t),
    contract_milestone_id: choice,
  });
}
export type MilestoneValues = z.infer<ReturnType<typeof createMilestoneSchema>>;

/** `WbsElementCreate` and `WbsElementUpdate`. */
export function createPartSchema(t: TFunction) {
  return z.object({
    name: requiredText(t, NAME_MAX),
    parent_id: choice,
    position: wholeNumber(t, 1, PARTS_MAX, { optional: true }),
  });
}
export type PartValues = z.infer<ReturnType<typeof createPartSchema>>;
