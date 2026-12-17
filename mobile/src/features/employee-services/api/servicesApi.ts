import { apiClient, resourceApi, type Schema } from '@/api';

export type ServiceCategory = Schema<'ServiceCategory'>;
export type ServiceRead = Schema<'EmployeeServiceRead'>;
export type ServiceCreate = Schema<'EmployeeServiceCreate'>;
export type ServiceUpdate = Schema<'EmployeeServiceUpdate'>;
export type OfferedService = Schema<'OfferedService'>;
export type ServiceSummary = Schema<'EmployeeServiceSummary'>;
export type OrderStatus = Schema<'OrderStatus'>;
export type OrderItem = Schema<'OrderListItem'>;
export type OrderRead = Schema<'OrderRead'>;
export type OwnOrder = Schema<'OwnOrderRead'>;

/** What the user can ask for now (D-111), in the order of the request catalogue. Asking is
 * raising a request of the service's type. */
export async function fetchOfferedServices(signal?: AbortSignal): Promise<OfferedService[]> {
  const url = '/me/employee-services';
  return (await apiClient.get<Schema<'OfferedServices'>>(url, { signal })).data.items;
}

/** What became of the user's own requests, the latest first. */
export const ownOrdersApi = resourceApi<OwnOrder, OwnOrder, never, never>('/me/service-orders');

/** What a department has to do for employees. */
export const ordersApi = resourceApi<OrderItem, OrderRead, never, never>('/service-orders');

/** The services themselves: which request types, and who does them. */
export const servicesApi = resourceApi<ServiceRead, ServiceRead, ServiceCreate, ServiceUpdate>(
  '/employee-services',
);
