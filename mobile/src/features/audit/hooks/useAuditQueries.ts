import { resourceQueries } from '@/api';

import { auditEventsApi, loginEventsApi, securityEventsApi } from '../api/auditApi';

export const auditEvents = resourceQueries('audit-events', auditEventsApi);
export const loginEvents = resourceQueries('login-events', loginEventsApi);
export const securityEvents = resourceQueries('security-events', securityEventsApi);
