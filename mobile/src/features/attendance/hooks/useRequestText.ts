import { useMemo } from 'react';
import { useTranslation } from 'react-i18next';

import { joinDetails, useFormatters, useLocalizedName } from '@/localization';

import type { CorrectionListItem, OvertimeListItem } from '../api/requestsApi';
import { useDayText } from './useDayText';

export type RequestItem = CorrectionListItem | OvertimeListItem;

/** The words for a correction or an overtime request: whose, for which day, and what is asked. */
export function useRequestText() {
  const { t } = useTranslation();
  const format = useFormatters();
  const name = useLocalizedName();
  const day = useDayText();
  return useMemo(() => {
    const asked = (item: RequestItem): string => {
      if ('minutes' in item) return format.duration(item.minutes);
      if (item.stays.length === 0) return t('attendance.corrections.notThere');
      return joinDetails(item.stays.map(day.times));
    };
    return {
      asked,
      date: (item: RequestItem) => day.date(item.work_date),
      employee: ({ employee }: RequestItem) => name(employee.full_name_en, employee.full_name_ar),
      /** HR entered it themselves, so nobody was asked to approve it. */
      entered: (item: RequestItem) => 'origin' in item && item.origin === 'entry',
    };
  }, [t, format, name, day]);
}
