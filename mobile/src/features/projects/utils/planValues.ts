import { normalDecimal } from '@/components';
import { plainDecimal } from '@/utils/decimals';
import { orNull, toWholeNumber } from '@/validation/fields';

import type { MilestoneRead, PartRead, PartUpdate, TaskRead } from '../api/planApi';
import type { MilestoneValues, PartValues, TaskValues } from '../schemas/planSchemas';

export const EMPTY_TASK: TaskValues = {
  title: '',
  element_id: '',
  priority: 'normal',
  assignee_ids: [],
  starts_on: null,
  due_on: null,
  planned_hours: '',
  depends_on_ids: [],
  description: '',
};

export const toTaskValues = (task: TaskRead): TaskValues => ({
  title: task.title,
  element_id: task.element_id ?? '',
  priority: task.priority,
  assignee_ids: task.assignees.map(({ id }) => id),
  starts_on: task.starts_on,
  due_on: task.due_on,
  planned_hours: task.planned_hours ? plainDecimal(task.planned_hours) : '',
  depends_on_ids: task.depends_on.map(({ id, title }) => ({ id, label: title })),
  description: task.description ?? '',
});

/** The hours stay text, as every decimal does (Rule §13). */
export const toTaskBody = (values: TaskValues) => ({
  title: values.title.trim(),
  description: orNull(values.description),
  element_id: orNull(values.element_id),
  priority: values.priority,
  starts_on: values.starts_on,
  due_on: values.due_on,
  planned_hours: values.planned_hours.trim() ? normalDecimal(values.planned_hours) : null,
  assignee_ids: values.assignee_ids,
  depends_on_ids: values.depends_on_ids.map(({ id }) => id),
});
export type TaskBody = ReturnType<typeof toTaskBody>;

export const EMPTY_MILESTONE: MilestoneValues = {
  name: '',
  due_on: null,
  contract_milestone_id: '',
};

export const toMilestoneValues = (milestone: MilestoneRead): MilestoneValues => ({
  name: milestone.name,
  due_on: milestone.due_on,
  contract_milestone_id: milestone.contract_milestone_id ?? '',
});

export const toMilestoneBody = (values: MilestoneValues) => ({
  name: values.name.trim(),
  due_on: values.due_on ?? '',
  contract_milestone_id: orNull(values.contract_milestone_id),
});

export const EMPTY_PART: PartValues = { name: '', parent_id: '', position: '' };

export const toPartValues = (part: PartRead): PartValues => ({
  name: part.name,
  parent_id: part.parent_id ?? '',
  position: String(part.position),
});

/** Its place is sent only when it was changed: a part moved under another goes last there, unless
 * the user says where. */
export function toPartBody(values: PartValues, record?: PartRead): Omit<PartUpdate, 'version'> {
  const position = toWholeNumber(values.position);
  const placed = position !== null && position !== record?.position;
  return {
    name: values.name.trim(),
    parent_id: orNull(values.parent_id),
    ...(placed ? { position } : {}),
  };
}

/** Where a part may stand: not under itself, nor under anything in it. */
export function possibleParents(parts: readonly PartRead[], partId?: string): PartRead[] {
  const within = new Set(partId ? [partId] : []);
  // Each part comes before those under it.
  for (const { id, parent_id: parent } of parts) if (parent && within.has(parent)) within.add(id);
  return parts.filter(({ id }) => !within.has(id));
}
