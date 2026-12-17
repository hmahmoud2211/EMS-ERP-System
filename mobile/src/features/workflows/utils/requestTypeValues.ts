import type { AppIconName } from '@/components';
import { orNull, toWholeNumber } from '@/validation/fields';

import { type RequestTypeRead, requestTypesApi } from '../api/workflowsApi';
import type { RequestTypeValues } from '../schemas/workflowSchemas';

/** A request filled in with a form; the other types are a module's own records. */
export const GENERIC_REQUEST = 'approvals.generic_request';

/** The icons a request type may take, each named under `workflows.icons.<icon>`. */
export const REQUEST_ICONS = [
  'file-document-outline',
  'briefcase-outline',
  'cash-multiple',
  'calendar-remove-outline',
  'clock-outline',
  'map-marker-outline',
  'earth',
  'badge-account-horizontal-outline',
  'account-plus-outline',
  'key-outline',
  'monitor',
  'cellphone',
  'office-building-outline',
  'email-outline',
  'bank-outline',
  'book-open-variant-outline',
  'shield-check-outline',
  'help-circle-outline',
] as const satisfies readonly AppIconName[];

export const EMPTY_TYPE: RequestTypeValues = {
  code: '',
  name_en: '',
  name_ar: '',
  description_en: '',
  description_ar: '',
  entity_type: GENERIC_REQUEST,
  form_definition_id: null,
  workflow_definition_id: null,
  department_id: null,
  icon: 'file-document-outline',
  display_order: '0',
  active: true,
};

export const toTypeValues = (type: RequestTypeRead): RequestTypeValues => ({
  code: type.code,
  name_en: type.name_en ?? '',
  name_ar: type.name_ar ?? '',
  description_en: type.description_en ?? '',
  description_ar: type.description_ar ?? '',
  entity_type: type.entity_type,
  form_definition_id: type.form_definition_id,
  workflow_definition_id: type.workflow_definition_id,
  department_id: type.department_id,
  icon: type.icon ?? '',
  display_order: String(type.display_order),
  active: type.active,
});

export const toTypeBody = (values: RequestTypeValues) => ({
  ...values,
  name_en: orNull(values.name_en),
  name_ar: orNull(values.name_ar),
  description_en: orNull(values.description_en),
  description_ar: orNull(values.description_ar),
  form_definition_id: values.entity_type === GENERIC_REQUEST ? values.form_definition_id : null,
  workflow_definition_id: values.workflow_definition_id ?? '',
  icon: orNull(values.icon),
  display_order: toWholeNumber(values.display_order) ?? 0,
});
type Body = ReturnType<typeof toTypeBody>;

// A type keeps its code and the kind of record it raises, and starts active.
export const sendType = {
  create: ({ active: _active, ...body }: Body, headers?: Record<string, string>) =>
    requestTypesApi.create(body, headers),
  update: (id: string, { code: _code, entity_type: _type, ...body }: Body & { version: number }) =>
    requestTypesApi.update(id, body),
};
