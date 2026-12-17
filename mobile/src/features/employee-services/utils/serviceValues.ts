import { toWholeNumber } from '@/validation/fields';

import type { ServiceRead } from '../api/servicesApi';
import type { ServiceValues } from '../schemas/serviceSchemas';

export const EMPTY_SERVICE: ServiceValues = {
  request_type_id: null,
  category: null,
  department_id: null,
  target_days: '',
  active: true,
};

export const toServiceValues = (service: ServiceRead): ServiceValues => ({
  request_type_id: service.request_type.id,
  category: service.category,
  department_id: service.department.id,
  target_days: service.target_days === null ? '' : String(service.target_days),
  active: service.active,
});

/** The form has checked that it has the choices it needs. */
export const toServiceBody = (values: ServiceValues) => ({
  request_type_id: values.request_type_id ?? '',
  category: values.category ?? 'other',
  department_id: values.department_id ?? '',
  target_days: toWholeNumber(values.target_days),
  active: values.active,
});
export type ServiceBody = ReturnType<typeof toServiceBody>;
