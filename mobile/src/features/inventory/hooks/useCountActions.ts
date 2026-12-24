import { router } from 'expo-router';
import { useTranslation } from 'react-i18next';

import type { ActionItem } from '@/components';
import { ROUTES } from '@/config/routes';
import { useRecordAction } from '@/hooks/useRecordAction';
import { usePermissions } from '@/permissions';

import { type CountRead, countsApi } from '../api/stockControlApi';
import { countLinesKey } from './useCountQueries';
import { adjustments, COUNT, counts } from './useStockQueries';

interface Step {
  id: string;
  version: number;
  action: 'complete' | 'cancel';
}

export interface CountState {
  /** Lines that nobody counted yet, and those that this device still has to send. */
  uncounted: number;
  unsent: number;
}

/** Ending a count: with an adjustment of its differences for somebody else to approve, or without
 * anything. */
export function useCountActions(count: CountRead | undefined, { uncounted, unsent }: CountState) {
  const { t } = useTranslation();
  const { can } = usePermissions();
  const step = useRecordAction(
    ({ id, version, action }: Step, headers) => countsApi.act(id, action, { version }, headers),
    [counts.keys.all, countLinesKey(count?.id ?? ''), adjustments.keys.all],
  );
  const items: ActionItem[] = [];
  if (count?.status === 'open' && can(COUNT)) {
    const run = (action: Step['action'], destructive: boolean) =>
      void step.run({
        send: { id: count.id, version: count.version, action },
        confirm: {
          title: t(`inventory.counts.${action}Title`),
          message: t(`inventory.counts.${action}Message`),
          confirmLabel: t(`inventory.counts.${action}`),
          destructive,
        },
        done: t(`inventory.counts.done.${action}`),
      });
    if (uncounted === 0 && unsent === 0) {
      items.push({
        key: 'complete',
        label: t('inventory.counts.complete'),
        icon: 'check-all',
        onPress: () => run('complete', false),
      });
    }
    items.push({
      key: 'cancel',
      label: t('inventory.counts.cancel'),
      icon: 'cancel',
      destructive: true,
      onPress: () => run('cancel', true),
    });
  }
  const adjustmentId = count?.adjustment?.id;
  if (adjustmentId) {
    items.push({
      key: 'adjustment',
      label: t('inventory.counts.adjustment'),
      icon: 'plus-minus-variant',
      onPress: () => router.push({ pathname: ROUTES.stockAdjustment, params: { adjustmentId } }),
    });
  }
  return items;
}
