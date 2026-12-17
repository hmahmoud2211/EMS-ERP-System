import { usePermissions } from '@/permissions';

import type { OwnOrder } from '../api/servicesApi';
import { ownOrders } from './useServiceQueries';

/** What becomes of one of the user's own requests once it is approved; undefined when no
 * department has anything to do for it. */
export function useOwnOrder(requestId: string, approved: boolean): OwnOrder | undefined {
  const { moduleOn } = usePermissions();
  const enabled = approved && moduleOn('employee_services');
  return ownOrders.useAll(enabled, { generic_request_id: requestId }).data?.[0];
}
