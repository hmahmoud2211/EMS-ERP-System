import { storedUploads, uploadedIds } from '@/utils/uploads';
import { orNull } from '@/validation/fields';

import type { AnnouncementRead } from '../api/announcementsApi';
import type { AnnouncementValues } from '../schemas/announcementSchema';

export const EMPTY_ANNOUNCEMENT: AnnouncementValues = {
  title_en: '',
  body_en: '',
  title_ar: '',
  body_ar: '',
  department_id: null,
  expires_on: null,
  files: [],
};

export const toAnnouncementValues = (item: AnnouncementRead): AnnouncementValues => ({
  title_en: item.title_en ?? '',
  body_en: item.body_en ?? '',
  title_ar: item.title_ar ?? '',
  body_ar: item.body_ar ?? '',
  department_id: item.department?.id ?? null,
  expires_on: item.expires_on,
  files: storedUploads(item.files),
});

export const toAnnouncementBody = (values: AnnouncementValues) => ({
  title_en: orNull(values.title_en),
  body_en: orNull(values.body_en),
  title_ar: orNull(values.title_ar),
  body_ar: orNull(values.body_ar),
  department_id: values.department_id,
  expires_on: values.expires_on,
  file_ids: uploadedIds(values.files),
});
export type AnnouncementBody = ReturnType<typeof toAnnouncementBody>;
