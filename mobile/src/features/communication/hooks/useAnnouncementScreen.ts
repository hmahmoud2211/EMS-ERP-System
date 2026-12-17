import { useLocalSearchParams } from 'expo-router';

import { useToday } from '@/hooks/useToday';
import { useLanguage } from '@/localization';
import { usePermissions } from '@/permissions';

import { standingOf, textsOf } from '../utils/announcements';
import { useAnnouncementActions } from './useAnnouncementActions';
import { announcements, VIEW } from './useAnnouncementQueries';

/** One announcement, in the reader's language if it is written in it; whoever writes it sees
 * every language. */
export function useAnnouncementScreen() {
  const { can } = usePermissions();
  const { announcementId = '' } = useLocalSearchParams<{ announcementId: string }>();
  const language = useLanguage();
  const today = useToday();
  const allowed = can(VIEW);
  const query = announcements.useOne(announcementId, allowed);
  const item = query.data;
  const texts = item ? textsOf(item, language) : [];
  return {
    allowed,
    query,
    item,
    texts: item?.can_manage ? texts : texts.slice(0, 1),
    standing: item ? standingOf(item, today) : null,
    actions: useAnnouncementActions(item),
  };
}
