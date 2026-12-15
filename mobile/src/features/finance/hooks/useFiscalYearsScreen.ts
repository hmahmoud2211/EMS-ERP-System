import { router } from 'expo-router';
import { useTranslation } from 'react-i18next';

import { ROUTES } from '@/config/routes';
import { useFormatters } from '@/localization';
import { usePermissions } from '@/permissions';

import type { FiscalYearRead } from '../api/structuresApi';
import { fiscalYears } from './useFinanceQueries';

/** The fiscal years, the latest first, each with how many of its periods are locked. */
export function useFiscalYearsScreen() {
  const { t } = useTranslation();
  const format = useFormatters();
  const { can } = usePermissions();
  const allowed = can('finance.view');
  return {
    allowed,
    query: fiscalYears.useList('', allowed),
    row: (year: FiscalYearRead) => {
      const locked = year.periods.filter((period) => period.status !== 'open').length;
      return {
        title: year.name,
        subtitle: t('finance.years.span', {
          start: format.calendarDate(year.start_date),
          end: format.calendarDate(year.end_date),
        }),
        meta: t('finance.years.locked', {
          locked: format.number(locked),
          total: format.number(year.periods.length),
        }),
        onPress: () =>
          router.push({ pathname: ROUTES.fiscalYear, params: { fiscalYearId: year.id } }),
      };
    },
    create: can('finance.fiscal_years.manage')
      ? { label: t('finance.years.new'), onPress: () => router.push(ROUTES.newFiscalYear) }
      : null,
  };
}
