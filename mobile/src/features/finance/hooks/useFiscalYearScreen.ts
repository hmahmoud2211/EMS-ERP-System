import { router, useLocalSearchParams } from 'expo-router';
import { useTranslation } from 'react-i18next';

import type { ActionItem } from '@/components';
import { useLifecycleLabel } from '@/hooks/useLifecycleLabel';
import { useRecordAction } from '@/hooks/useRecordAction';
import { joinDetails, useFormatters } from '@/localization';
import { usePermissions } from '@/permissions';

import { type AccountingPeriodRead, fiscalYearsApi, periodsApi } from '../api/structuresApi';
import { fiscalYears } from './useFinanceQueries';

type Change = 'lock' | 'unlock';

/** A fiscal year's periods. Locking one stops anything being posted into it until it is unlocked;
 * the API asks for a recent sign-in for both. */
export function useFiscalYearScreen() {
  const { t } = useTranslation();
  const format = useFormatters();
  const label = useLifecycleLabel();
  const { can } = usePermissions();
  const { fiscalYearId = '' } = useLocalSearchParams<{ fiscalYearId: string }>();
  const allowed = can('finance.view');
  const locks = can('finance.periods.lock');
  const query = fiscalYears.useOne(fiscalYearId, allowed);
  const year = query.data;
  const period = useRecordAction(
    ({ id, version, change }: { id: string; version: number; change: Change }, headers) =>
      periodsApi.act(id, change, { version }, headers),
    [fiscalYears.keys.all],
  );
  const removal = useRecordAction(
    (id: string) => fiscalYearsApi.remove(id),
    [fiscalYears.keys.all],
  );

  const change = (each: AccountingPeriodRead) => {
    const next: Change = each.status === 'open' ? 'lock' : 'unlock';
    const month = format.month(each.start_date);
    void period.run({
      send: { id: each.id, version: each.version, change: next },
      confirm: {
        title: t(`finance.periods.${next}Title`, { month }),
        message: t(`finance.periods.${next}Message`),
        confirmLabel: t(`finance.periods.${next}`),
        destructive: next === 'unlock',
      },
      done: t(`finance.periods.${next}ed`),
    });
  };
  const row = (each: AccountingPeriodRead) => {
    const title = format.month(each.start_date);
    const by =
      each.locked_at && joinDetails([each.locked_by?.display_name, format.date(each.locked_at)]);
    const changes = locks && each.status !== 'closed';
    return {
      key: each.id,
      title,
      subtitle: by || undefined,
      status: each.status,
      accessibilityLabel: [title, label(each.status), by].filter(Boolean).join(', '),
      accessibilityHint: changes
        ? t(each.status === 'open' ? 'finance.periods.lock' : 'finance.periods.unlock')
        : undefined,
      onPress: changes ? () => change(each) : undefined,
    };
  };

  const remove = async () => {
    const worked = await removal.run({
      send: fiscalYearId,
      confirm: {
        title: t('records.confirm.deleteTitle', { name: year?.name ?? '' }),
        message: t('finance.years.deleteMessage'),
        confirmLabel: t('actions.delete'),
        destructive: true,
      },
      done: t('records.done.deleted'),
    });
    if (worked && router.canGoBack()) router.back();
  };
  const actions: ActionItem[] = can('finance.fiscal_years.manage')
    ? [
        {
          key: 'delete',
          label: t('actions.delete'),
          icon: 'delete-outline',
          destructive: true,
          onPress: () => void remove(),
        },
      ]
    : [];
  return {
    allowed,
    query,
    title: year?.name ?? t('finance.years.one'),
    periods: year?.periods.map(row),
    locks,
    actions,
  };
}
