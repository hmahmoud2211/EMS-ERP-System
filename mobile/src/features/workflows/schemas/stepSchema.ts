import type { TFunction } from 'i18next';
import type { Path } from 'react-hook-form';
import { z } from 'zod';

import {
  type Condition,
  type ConditionFact,
  conditionField,
  NO_CONDITION,
  toCondition,
  toConditionValues,
} from '@/components';
import {
  optionalText,
  orNull,
  requireOneName,
  toWholeNumber,
  wholeNumber,
} from '@/validation/fields';

import type { StepRead, StepWrite } from '../api/workflowsApi';
import type { Place } from '../utils/stages';

const MAX_LEVEL = 10;
const MAX_HOURS = 2160;

/** A `StepWrite`, with the settings of every way to find an approver side by side. */
export const createStepSchema = (facts: readonly ConditionFact[]) => (t: TFunction) =>
  z
    .object({
      name_en: optionalText(t, 200),
      name_ar: optionalText(t, 200),
      place: z.custom<Place>(),
      parallel_mode: z.enum(['all', 'any']),
      resolver_type: z
        .string()
        .nullable()
        .refine((type): boolean => type !== null, t('validation.required')),
      level: wholeNumber(t, 1, MAX_LEVEL, { optional: true }),
      role: z.string().nullable(),
      scope: z.enum(['organization', 'branch', 'department']),
      user_id: z.string().nullable(),
      condition: conditionField(t, facts),
      sla_hours: wholeNumber(t, 1, MAX_HOURS, { optional: true }),
      escalation_action: z.enum(['none', 'notify', 'reassign_to_manager']),
    })
    .superRefine(requireOneName(t, 'name_en', 'name_ar'))
    .superRefine((values, context) => {
      const missing = (path: string) =>
        context.addIssue({ code: 'custom', path: [path], message: t('validation.required') });
      if (values.resolver_type === 'manager_level' && values.level === '') missing('level');
      if (values.resolver_type === 'role_in_scope' && !values.role) missing('role');
      if (values.resolver_type === 'specific_user' && !values.user_id) missing('user_id');
      if (values.escalation_action !== 'none' && values.sla_hours === '') missing('sla_hours');
    });
export type StepValues = z.infer<ReturnType<ReturnType<typeof createStepSchema>>>;

export const EMPTY_STEP: StepValues = {
  name_en: '',
  name_ar: '',
  place: 'after:0',
  parallel_mode: 'all',
  resolver_type: null,
  level: '',
  role: null,
  scope: 'organization',
  user_id: null,
  condition: NO_CONDITION,
  sla_hours: '',
  escalation_action: 'none',
};

const text = (value: unknown) => (typeof value === 'string' ? value : null);

export function toStepValues(
  step: StepRead,
  place: Place,
  facts: readonly ConditionFact[],
): StepValues {
  const { level, role, scope, user_id } = step.resolver_config;
  return {
    name_en: step.name_en ?? '',
    name_ar: step.name_ar ?? '',
    place,
    parallel_mode: step.parallel_mode,
    resolver_type: step.resolver_type,
    level: typeof level === 'number' ? String(level) : '',
    role: text(role),
    scope: scope === 'branch' || scope === 'department' ? scope : 'organization',
    user_id: text(user_id),
    condition: toConditionValues(step.condition as Condition | null, facts),
    sla_hours: step.sla_hours === null ? '' : String(step.sla_hours),
    escalation_action: step.escalation_action,
  };
}

/** Only the chosen way's own settings are sent. */
function resolverConfig(values: StepValues): Record<string, unknown> {
  switch (values.resolver_type) {
    case 'manager_level':
      return { level: toWholeNumber(values.level) };
    case 'role_in_scope':
      return { role: values.role, scope: values.scope };
    case 'specific_user':
      return { user_id: values.user_id };
    default:
      return {};
  }
}

export function toStep(
  values: StepValues,
  facts: readonly ConditionFact[],
): Omit<StepWrite, 'step_order'> {
  return {
    name_en: orNull(values.name_en),
    name_ar: orNull(values.name_ar),
    parallel_mode: values.parallel_mode,
    resolver_type: values.resolver_type ?? '',
    resolver_config: resolverConfig(values),
    condition: toCondition(values.condition, facts) as StepWrite['condition'],
    sla_hours: toWholeNumber(values.sla_hours),
    escalation_action: values.escalation_action,
  };
}

/** The form's fields the API may name in its errors, once `stepField` has renamed them. */
export const STEP_API_NAMES: Path<StepValues>[] = [
  'name_en',
  'name_ar',
  'parallel_mode',
  'resolver_type',
  'condition.match',
  'sla_hours',
  'escalation_action',
];

/** The form's field for an error the API names by the step's place in the list. */
export function stepField(index: number) {
  const prefix = `steps.${index}.`;
  return (field: string): string => {
    if (!field.startsWith(prefix)) return field;
    const [name = ''] = field.slice(prefix.length).split('.');
    if (name === 'resolver_config') return 'resolver_type';
    return name === 'condition' ? 'condition.match' : name;
  };
}
