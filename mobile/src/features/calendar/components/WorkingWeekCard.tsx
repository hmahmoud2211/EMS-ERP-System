import { useTranslation } from 'react-i18next';

import { AppCard, DetailRow, StatusBadge } from '@/components';
import { timeZoneLabel, useFormatters, useLocalizedName } from '@/localization';

import type { WorkCalendarRead } from '../api/workCalendarsApi';
import { WEEKDAYS } from '../utils/month';

/** The hours of each weekday, whose clock they are on, and the branches that keep them. */
export function WorkingWeekCard({ calendar }: { calendar: WorkCalendarRead }) {
  const { t } = useTranslation();
  const format = useFormatters();
  const name = useLocalizedName();
  return (
    <AppCard title={t('calendar.workCalendars.hours')}>
      {calendar.is_default && (
        <StatusBadge
          label={t('calendar.workCalendars.default')}
          tone="info"
          icon="check-circle-outline"
        />
      )}
      {WEEKDAYS.map((weekday) => {
        const hours = calendar.days.find((day) => day.weekday === weekday);
        return (
          <DetailRow
            key={weekday}
            label={format.weekday(weekday)}
            value={
              hours
                ? t('values.range', {
                    start: format.clockTime(hours.start_time),
                    end: format.clockTime(hours.end_time),
                  })
                : t('calendar.dayOff')
            }
          />
        );
      })}
      <DetailRow
        label={t('calendar.workCalendars.timeZone')}
        value={
          calendar.timezone
            ? timeZoneLabel(calendar.timezone)
            : t('calendar.workCalendars.organizationTimeZone')
        }
      />
      {calendar.branches.length > 0 && (
        <DetailRow
          label={t('calendar.workCalendars.branches')}
          value={calendar.branches
            .map((branch) => name(branch.name_en, branch.name_ar))
            .join(t('app.listSeparator'))}
        />
      )}
    </AppCard>
  );
}
