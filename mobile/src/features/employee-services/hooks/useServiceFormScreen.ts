import { useTranslation } from 'react-i18next';

import { ROUTES } from '@/config/routes';
import { useDepartmentSource } from '@/features/organizations';
import { useRequestTypeSource } from '@/features/workflows';
import { useRecordForm } from '@/hooks/useRecordForm';
import { useLocalizedName } from '@/localization';
import { goBack } from '@/navigation/goBack';

import { servicesApi } from '../api/servicesApi';
import { createServiceSchema } from '../schemas/serviceSchemas';
import { CATEGORIES, CATEGORY_ICONS } from '../utils/categories';
import {
  EMPTY_SERVICE,
  type ServiceBody,
  toServiceBody,
  toServiceValues,
} from '../utils/serviceValues';
import { MANAGE, services } from './useServiceQueries';
import { useServiceText } from './useServiceText';

// A service keeps its request type, and starts active.
const send = {
  create: ({ active: _active, ...body }: ServiceBody, headers?: Record<string, string>) =>
    servicesApi.create(body, headers),
  update: (id: string, { request_type_id: _type, ...body }: ServiceBody & { version: number }) =>
    servicesApi.update(id, body),
};

/** A new service, or who does one, in how many days, and whether it is still offered (D-111). */
export function useServiceFormScreen() {
  const { t } = useTranslation();
  const name = useLocalizedName();
  const text = useServiceText();
  const { form, record, editing, screen } = useRecordForm({
    param: 'serviceId',
    permissions: { create: MANAGE, update: MANAGE },
    useRecord: services.useOne,
    send,
    refresh: [services.keys.all],
    schema: createServiceSchema,
    empty: EMPTY_SERVICE,
    toValues: toServiceValues,
    toBody: toServiceBody,
    apiFields: ['request_type_id', 'category', 'department_id', 'target_days'],
    titles: {
      create: 'employeeServices.catalogue.new',
      update: 'employeeServices.catalogue.edit',
      created: 'records.done.created',
      saved: 'records.done.saved',
    },
    onSaved: () => goBack(ROUTES.serviceCatalogue),
  });
  const department = record?.department;
  return {
    screen,
    control: form.control,
    editing,
    /** What a service being edited is called. */
    service: record ? text.service(record) : null,
    requestTypes: useRequestTypeSource(),
    categories: CATEGORIES.map((value) => ({
      value,
      label: t(`employeeServices.categories.${value}`),
      icon: CATEGORY_ICONS[value],
    })),
    departments: useDepartmentSource(),
    departmentLabel: department ? name(department.name_en, department.name_ar) : null,
  };
}
