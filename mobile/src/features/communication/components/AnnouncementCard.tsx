import { useTranslation } from 'react-i18next';

import { AppCard, AppText, DetailRow, LifecycleBadge } from '@/components';
import type { LifecycleStatus } from '@/constants/lifecycle';
import { useFormatters } from '@/localization';

import type { AnnouncementRead } from '../api/announcementsApi';
import { useAnnouncementText } from '../hooks/useAnnouncementText';

export interface AnnouncementCardProps {
  item: AnnouncementRead;
  standing: LifecycleStatus | null;
}

/** Whom it is for, who published it and when, and for how long it is shown. */
export function AnnouncementCard({ item, standing }: AnnouncementCardProps) {
  const { t } = useTranslation();
  const format = useFormatters();
  const text = useAnnouncementText();
  const { published_at: at, expires_on: until } = item;
  return (
    <AppCard>
      {item.can_manage && standing && <LifecycleBadge status={standing} />}
      <DetailRow label={t('communication.fields.audience')} value={text.audience(item)} />
      {at !== null && (
        <>
          <DetailRow
            label={t('communication.fields.publishedBy')}
            value={item.published_by?.display_name}
          />
          <DetailRow label={t('communication.fields.publishedAt')} value={format.dateTime(at)} />
        </>
      )}
      {until !== null && (
        <DetailRow label={t('communication.fields.expiresOn')} value={format.calendarDate(until)} />
      )}
      {item.status === 'draft' && (
        <AppText tone="secondary">{t('communication.draftNotice')}</AppText>
      )}
    </AppCard>
  );
}
