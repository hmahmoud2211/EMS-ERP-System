import type { UseQueryResult } from '@tanstack/react-query';
import { useTranslation } from 'react-i18next';

import { AppCard, AppText, DetailRow, NoticeCard, QueryState } from '@/components';
import { useFormatters } from '@/localization';

import type { LeavePreview } from '../api/leaveApi';
import { useLeaveText } from '../hooks/useLeaveText';
import { useRefusalText } from '../hooks/useRefusalText';

export interface PreviewCardProps {
  preview: UseQueryResult<LeavePreview>;
}

/** What a leave would come to: the days that count, what they leave of each balance, and why it
 * would be refused, all worked out by the API. */
export function PreviewCard({ preview }: PreviewCardProps) {
  const { t } = useTranslation();
  const format = useFormatters();
  const text = useLeaveText();
  const refusalText = useRefusalText();
  const { data } = preview;
  if (!data) {
    return (
      <AppCard title={t('leave.preview.title')}>
        <QueryState query={preview} />
      </AppCard>
    );
  }
  const { refusal } = data;
  return (
    <>
      <AppCard title={t('leave.preview.title')}>
        <AppText variant="title" accessibilityLiveRegion="polite">
          {format.days(data.days)}
        </AppText>
        {data.effects.map((effect) => (
          <DetailRow
            key={`${effect.leave_type.id}-${effect.effective_on}`}
            label={text.effect(effect, data.effects)}
            value={t('leave.preview.effect', {
              before: format.days(effect.before),
              after: format.days(effect.after),
            })}
          />
        ))}
      </AppCard>
      {refusal && (
        <NoticeCard
          tone="warning"
          title={t('leave.preview.refused')}
          message={refusalText(refusal)}
        />
      )}
    </>
  );
}
