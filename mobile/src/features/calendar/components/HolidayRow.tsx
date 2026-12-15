import { useTranslation } from 'react-i18next';

import { ListItem } from '@/components';
import { useFormatters, useLocalizedName } from '@/localization';

import type { HolidayRead } from '../api/workCalendarsApi';

export interface HolidayRowProps {
  holiday: HolidayRead;
  /** Opens it, for whoever looks after holidays. */
  open?: () => void;
}

/** A holiday in its calendar: its name and its days. */
export function HolidayRow({ holiday, open }: HolidayRowProps) {
  const { t } = useTranslation();
  const format = useFormatters();
  const name = useLocalizedName();
  const start = format.calendarDate(holiday.starts_on);
  const days =
    holiday.ends_on === holiday.starts_on
      ? start
      : t('values.range', { start, end: format.calendarDate(holiday.ends_on) });
  return (
    <ListItem
      title={name(holiday.name_en, holiday.name_ar)}
      subtitle={[days, holiday.is_half_day && t('calendar.holidays.half')]
        .filter(Boolean)
        .join(' · ')}
      onPress={open}
    />
  );
}
