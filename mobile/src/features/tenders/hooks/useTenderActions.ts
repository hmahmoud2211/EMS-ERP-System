import { router } from 'expo-router';
import { useTranslation } from 'react-i18next';

import type { ActionItem } from '@/components';
import { ROUTES } from '@/config/routes';
import { useDeleteAction } from '@/hooks/useDeleteAction';
import { useRecordAction } from '@/hooks/useRecordAction';
import { goBack } from '@/navigation/goBack';
import { usePermissions } from '@/permissions';

import { type TenderRead, tendersApi } from '../api/tendersApi';
import { OUTCOME_LOOKS, outcomesAfter } from '../constants/tenderLooks';
import { AFTER_TENDER_CHANGE } from './useTenderQueries';

/**
 * What the user may do with a tender (D-129): change it while it is open, hand it in with its
 * offers, write down its outcome, and delete one opened by mistake. Handing it in and whether it
 * was won take `tenders.submit`; not bidding and a cancellation, `tenders.update`.
 */
export function useTenderActions(tender: TenderRead | undefined) {
  const { t } = useTranslation();
  const { can, moduleOn } = usePermissions();
  const { run } = useRecordAction(
    ({ id, version }: Pick<TenderRead, 'id' | 'version'>, headers) =>
      tendersApi.act(id, 'submit', { version }, headers),
    AFTER_TENDER_CHANGE,
  );
  const removing = useDeleteAction({
    send: tendersApi.remove,
    refresh: AFTER_TENDER_CHANGE,
    record: tender?.can_delete ? tender : null,
    name: tender?.number ?? '',
    message: t('tenders.deleteMessage'),
    onDeleted: () => goBack(ROUTES.tenders),
  });
  if (!tender) return [];
  const params = { tenderId: tender.id };
  const open = tender.status === 'open';
  const items: ActionItem[] = [];
  if (open && tender.can_update) {
    items.push({
      key: 'edit',
      label: t('tenders.actions.edit'),
      icon: 'pencil-outline',
      onPress: () => router.push({ pathname: ROUTES.editTender, params }),
    });
  }
  if (open && tender.can_submit) {
    const confirm = {
      title: t('tenders.submit.title'),
      message: t('tenders.submit.message'),
      confirmLabel: t('tenders.actions.submit'),
    };
    items.push({
      key: 'submit',
      label: t('tenders.actions.submit'),
      icon: 'send-check-outline',
      onPress: () => void run({ send: tender, confirm, done: t('tenders.done.submitted') }),
    });
  }
  for (const outcome of outcomesAfter(tender.status)) {
    const allowed =
      outcome === 'award' || outcome === 'lose' ? tender.can_submit : tender.can_update;
    if (!allowed) continue;
    items.push({
      key: outcome,
      label: t(OUTCOME_LOOKS[outcome].label),
      icon: OUTCOME_LOOKS[outcome].icon,
      onPress: () =>
        router.push({ pathname: ROUTES.tenderOutcome, params: { ...params, outcome } }),
    });
  }
  // Made into a contract once (D-130): the contract's form says if it already was.
  if (tender.status === 'awarded' && moduleOn('contracts') && can('contracts.create')) {
    items.push({
      key: 'contract',
      label: t('tenders.actions.contract'),
      icon: 'file-certificate-outline',
      onPress: () =>
        router.push({ pathname: ROUTES.newCustomerContract, params: { tenderId: tender.id } }),
    });
  }
  return [...items, ...removing];
}
