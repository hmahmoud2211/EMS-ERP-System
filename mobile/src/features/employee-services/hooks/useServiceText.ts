import { useMemo } from 'react';
import { useTranslation } from 'react-i18next';

import { useLifecycleLabel } from '@/hooks/useLifecycleLabel';
import { useToday } from '@/hooks/useToday';
import { useFormatters, useLocalizedName } from '@/localization';

import type { OrderStatus, ServiceSummary } from '../api/servicesApi';
import { isLate, lookOf } from '../utils/orders';

interface Dated {
  status: OrderStatus;
  due_on: string | null;
}

/** The words for a service and for what becomes of one that was asked for. */
export function useServiceText() {
  const { t } = useTranslation();
  const format = useFormatters();
  const name = useLocalizedName();
  const label = useLifecycleLabel();
  const today = useToday();
  return useMemo(
    () => ({
      /** A service is called what its request type is. */
      service: ({ request_type: type }: Pick<ServiceSummary, 'request_type'>) =>
        name(type.name_en, type.name_ar),
      status: (status: OrderStatus) => label(lookOf(status)),
      /** "Within 3 days", from the approval on; null where no time is promised. */
      within: (days: number | null): string | null => {
        if (days === null) return null;
        return days === 0
          ? t('employeeServices.sameDay')
          : t('employeeServices.within', { days: format.days(String(days)) });
      },
      /** "Due 3 Mar 2027" while it isn't done, and whether that day has passed. */
      due: (order: Dated): string | null => {
        if (order.due_on === null || (order.status !== 'open' && order.status !== 'in_progress')) {
          return null;
        }
        const date = format.calendarDate(order.due_on);
        return t(isLate(order, today) ? 'employeeServices.late' : 'employeeServices.due', { date });
      },
      /** The same beside "To be done by", which says the rest. */
      dueOn: (order: Dated & { due_on: string }): string => {
        const date = format.calendarDate(order.due_on);
        return isLate(order, today) ? t('employeeServices.late', { date }) : date;
      },
    }),
    [t, format, name, label, today],
  );
}
