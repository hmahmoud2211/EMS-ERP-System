import { useCallback } from 'react';
import { useTranslation } from 'react-i18next';

import { useFormatters } from '@/localization';

import type { LeavePreview } from '../api/leaveApi';

/** Why a leave would be refused, in the API's words, and what could be instead where it says. */
export function useRefusalText() {
  const { t } = useTranslation();
  const format = useFormatters();
  return useCallback(
    ({ message, params }: NonNullable<LeavePreview['refusal']>): string => {
      const bound = params.min
        ? t('leave.preview.earliest', { date: format.calendarDate(params.min) })
        : params.max && t('leave.preview.longest', { days: format.days(params.max) });
      return bound ? `${message} ${bound}` : message;
    },
    [t, format],
  );
}
