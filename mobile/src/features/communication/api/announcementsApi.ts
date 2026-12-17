import { resourceApi, type Schema } from '@/api';

export type AnnouncementItem = Schema<'AnnouncementListItem'>;
export type AnnouncementRead = Schema<'AnnouncementRead'>;
export type AnnouncementStatus = Schema<'AnnouncementStatus'>;
export type AnnouncementCreate = Schema<'AnnouncementCreate'>;
export type AnnouncementUpdate = Schema<'AnnouncementUpdate'>;

/** What the user is told now, the latest first (D-111). One by its id, its writers also read
 * before it is published and once it is over. */
export const announcementsApi = resourceApi<
  AnnouncementItem,
  AnnouncementRead,
  AnnouncementCreate,
  AnnouncementUpdate
>('/announcements');

/** What the user may write, whatever its status, the last written first. */
export const managedApi = resourceApi<AnnouncementItem, never, never, never>(
  '/announcements/managed',
);
