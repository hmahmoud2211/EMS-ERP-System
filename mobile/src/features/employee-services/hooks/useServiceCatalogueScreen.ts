import { useTranslation } from 'react-i18next';

import { ROUTES } from '@/config/routes';
import { useRecordList } from '@/hooks/useRecordList';
import { joinDetails, useLocalizedName } from '@/localization';

import type { ServiceRead } from '../api/servicesApi';
import { MANAGE, services, VIEW } from './useServiceQueries';
import { useServiceText } from './useServiceText';

/** What employees can ask for, and which department does it. */
export function useServiceCatalogueScreen() {
  const { t } = useTranslation();
  const name = useLocalizedName();
  const text = useServiceText();
  return useRecordList<ServiceRead>({
    view: VIEW,
    useList: services.useList,
    describe: (service) => ({
      title: text.service(service),
      subtitle: joinDetails([
        t(`employeeServices.categories.${service.category}`),
        name(service.department.name_en, service.department.name_ar),
        text.within(service.target_days),
      ]),
      inactive: !service.active,
    }),
    open: { permission: MANAGE, route: ROUTES.employeeService, param: 'serviceId' },
    create: {
      permission: MANAGE,
      route: ROUTES.newEmployeeService,
      label: 'employeeServices.catalogue.new',
    },
  });
}
