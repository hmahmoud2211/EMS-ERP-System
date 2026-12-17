import type { LifecycleStatus } from '@/constants/lifecycle';

import type { AnnouncementItem, AnnouncementRead } from '../api/announcementsApi';

type Standing = Pick<AnnouncementItem, 'status' | 'expires_on'>;

/** Where one stands: published, and past the last day it is shown, it is over. */
export function standingOf(item: Standing, today: string): LifecycleStatus {
  const over = item.expires_on !== null && item.expires_on < today;
  return item.status === 'published' && over ? 'ended' : item.status;
}

export interface AnnouncementText {
  language: 'en' | 'ar';
  title: string;
  body: string;
}

type Texts = Pick<AnnouncementRead, 'title_en' | 'title_ar' | 'body_en' | 'body_ar'>;

/** What it says, in the languages it is written in: the reader's first, if it is one of them. */
export function textsOf(item: Texts, language: string): AnnouncementText[] {
  const texts: AnnouncementText[] = [];
  if (item.title_en !== null && item.body_en !== null) {
    texts.push({ language: 'en', title: item.title_en, body: item.body_en });
  }
  if (item.title_ar !== null && item.body_ar !== null) {
    texts.push({ language: 'ar', title: item.title_ar, body: item.body_ar });
  }
  return language === 'ar' ? texts.reverse() : texts;
}
