import { resourceQueries } from '@/api';

import { announcementsApi, managedApi } from '../api/announcementsApi';

export const VIEW = 'communication.announcements.view';
export const PUBLISH = 'communication.announcements.publish';

export const announcements = resourceQueries('announcements', announcementsApi);
export const managed = resourceQueries('managed-announcements', managedApi);

/** What writing one changes. */
export const AFTER_CHANGE = [announcements.keys.all, managed.keys.all] as const;
