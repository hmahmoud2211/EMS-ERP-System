import { router } from 'expo-router';
import { useTranslation } from 'react-i18next';

import type { HubSection } from '@/components';
import { ROUTES } from '@/config/routes';
import { knownIcon } from '@/constants/icons';
import { useHubSections } from '@/hooks/useHubSections';
import { usePermissions } from '@/permissions';

import type { OfferedService, OwnOrder } from '../api/servicesApi';
import { OWN_LINKS, SERVICE_LINKS } from '../constants/serviceLinks';
import { CATEGORIES, CATEGORY_ICONS } from '../utils/categories';
import { lookOf, PENDING } from '../utils/orders';
import { ownOrders, useOfferedServicesQuery } from './useServiceQueries';
import { useServiceText } from './useServiceText';

/** What employees do for themselves (D-111): what they can ask for, what is being done for them,
 * and the way to their own records in the other modules. */
export function useEmployeeServicesScreen() {
  const { t } = useTranslation();
  const text = useServiceText();
  const { can, moduleOn } = usePermissions();
  const allowed = moduleOn('employee_services');
  const offered = useOfferedServicesQuery(allowed);
  const pending = ownOrders.useAll(allowed, { status: PENDING });
  const { sections } = useHubSections(SERVICE_LINKS);
  // A service is asked for with a request: without those there is nobody to ask.
  const canAsk = moduleOn('approvals') && can('approvals.requests.create');
  const service = (each: OfferedService) => ({
    key: each.id,
    title: text.service(each),
    subtitle: text.within(each.target_days) ?? undefined,
    icon: knownIcon(each.request_type.icon, CATEGORY_ICONS[each.category]),
    onPress: () =>
      router.push({
        pathname: ROUTES.newRequest,
        params: { requestTypeId: each.request_type.id },
      }),
  });
  const mine = OWN_LINKS.filter((link) => moduleOn(link.module)).map((link): HubSection => ({
    key: link.key,
    group: t('employeeServices.hub.mine'),
    title: t(link.title),
    icon: link.icon,
    onPress: () => router.push(link.route),
  }));
  return {
    allowed,
    query: offered,
    categories: CATEGORIES.map((category) => ({
      key: category,
      title: t(`employeeServices.categories.${category}`),
      services: canAsk
        ? (offered.data ?? []).filter((each) => each.category === category).map(service)
        : [],
    })).filter(({ services }) => services.length > 0),
    pending: (pending.data ?? []).map((order: OwnOrder) => ({
      key: order.id,
      title: text.service(order.service),
      subtitle: order.number,
      meta: text.due(order) ?? undefined,
      status: lookOf(order.status),
      accessibilityLabel: [
        text.service(order.service),
        order.number,
        text.due(order),
        text.status(order.status),
      ]
        .filter(Boolean)
        .join(t('app.listSeparator')),
      // Their request says what they asked for, and what became of it.
      onPress: () =>
        router.push({
          pathname: ROUTES.request,
          params: { requestId: order.generic_request_id },
        }),
    })),
    sections: [...mine, ...sections],
  };
}
