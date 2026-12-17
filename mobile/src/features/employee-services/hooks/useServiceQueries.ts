import { useQuery } from '@tanstack/react-query';

import { resourceQueries } from '@/api';

import { fetchOfferedServices, ordersApi, ownOrdersApi, servicesApi } from '../api/servicesApi';

export const VIEW = 'employee_services.view';
export const FULFIL = 'employee_services.requests.fulfil';
export const MANAGE = 'employee_services.catalogue.manage';

export const services = resourceQueries('employee-services', servicesApi);
export const orders = resourceQueries('service-orders', ordersApi);
export const ownOrders = resourceQueries('own-service-orders', ownOrdersApi);
export const ownOrderKeys = ownOrders.keys;

const offeredKey = [...services.keys.all, 'offered'] as const;

/** What starting or closing an order changes. */
export const AFTER_ORDER_CHANGE = [orders.keys.all, ownOrders.keys.all] as const;

export function useOfferedServicesQuery(enabled: boolean) {
  return useQuery({
    queryKey: offeredKey,
    queryFn: ({ signal }) => fetchOfferedServices(signal),
    enabled,
  });
}
