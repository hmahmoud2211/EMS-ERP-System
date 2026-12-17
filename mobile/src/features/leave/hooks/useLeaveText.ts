import { useMemo } from 'react';
import { useTranslation } from 'react-i18next';

import { joinDetails, useFormatters, useLocalizedName } from '@/localization';

import type { LeaveEffect } from '../api/leaveApi';
import type { LeaveTypeSummary } from '../api/setUpApi';
import { type LeaveSpan, partOf } from '../utils/leaveDays';

interface Named {
  full_name_en: string | null;
  full_name_ar: string | null;
}

/** The words for a leave: whose, of which type, and from when to when. */
export function useLeaveText() {
  const { t } = useTranslation();
  const format = useFormatters();
  const name = useLocalizedName();
  return useMemo(
    () => ({
      type: (type: Pick<LeaveTypeSummary, 'name_en' | 'name_ar'>) =>
        name(type.name_en, type.name_ar),
      employee: (employee: Named) => name(employee.full_name_en, employee.full_name_ar),
      /** Which balance a leave is taken off; one that lasts into the next leave year says from when
       * on for the second of the two. */
      effect: (effect: LeaveEffect, all: readonly LeaveEffect[]): string => {
        const type = name(effect.leave_type.name_en, effect.leave_type.name_ar);
        const isNextYear = all.some(
          (other) =>
            other.leave_type.id === effect.leave_type.id &&
            other.effective_on < effect.effective_on,
        );
        return isNextYear
          ? t('leave.preview.from', { type, date: format.calendarDate(effect.effective_on) })
          : type;
      },
      /** "15 Dec 2026, morning", or "15 Dec 2026 – 18 Dec 2026 · from midday on". */
      span: (leave: LeaveSpan): string => {
        const start = format.calendarDate(leave.starts_on);
        const part = partOf(leave);
        if (part !== null) {
          return part === 'full' ? start : t(`leave.span.${part}`, { date: start });
        }
        return joinDetails([
          t('values.range', { start, end: format.calendarDate(leave.ends_on) }),
          leave.starts_midday && t('leave.span.startsMidday'),
          leave.ends_midday && t('leave.span.endsMidday'),
        ]);
      },
    }),
    [t, format, name],
  );
}
