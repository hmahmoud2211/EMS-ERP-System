import { orNull } from '@/validation/fields';

import type { ProjectCreate, ProjectRead } from '../api/projectsApi';
import type { ProjectValues, StartValues } from '../schemas/projectSchemas';

export const EMPTY_PROJECT: ProjectValues = {
  name: '',
  description: '',
  category_id: null,
  department_id: null,
  branch_id: null,
  manager_user_id: null,
  location: '',
  priority: 'normal',
  starts_on: null,
  due_on: null,
};

/** A new project: from the contract that the route names, if it does. Whoever sees no contracts
 * starts one without. */
export const emptyStart = (contractId: string | null, contracts: boolean): StartValues => ({
  ...EMPTY_PROJECT,
  source: contracts ? 'contract' : 'none',
  contract_id: contracts ? contractId : null,
  customer_id: null,
});

export const toProjectValues = (project: ProjectRead): ProjectValues => ({
  name: project.name,
  description: project.description ?? '',
  category_id: project.category.id,
  department_id: project.department.id,
  branch_id: project.branch?.id ?? null,
  manager_user_id: project.manager?.id ?? null,
  location: project.location ?? '',
  priority: project.priority,
  starts_on: project.starts_on,
  due_on: project.due_on,
});

const toDetails = (values: ProjectValues | StartValues) => ({
  description: orNull(values.description),
  category_id: values.category_id ?? '',
  department_id: values.department_id ?? '',
  branch_id: values.branch_id,
  location: orNull(values.location),
  priority: values.priority,
  starts_on: values.starts_on,
  due_on: values.due_on,
});

/** A project always has a manager: with none chosen, the one it has stays. */
export const toProjectBody = (values: ProjectValues) => ({
  ...toDetails(values),
  name: values.name.trim(),
  ...(values.manager_user_id ? { manager_user_id: values.manager_user_id } : {}),
});
export type ProjectBody = ReturnType<typeof toProjectBody>;

/** Only what belongs to its source is sent: a contract says whose the project is. */
export const toStartBody = (values: StartValues): ProjectCreate => ({
  ...toDetails(values),
  name: orNull(values.name),
  manager_user_id: values.manager_user_id,
  ...(values.source === 'contract'
    ? { contract_id: values.contract_id }
    : { customer_id: values.customer_id }),
});
