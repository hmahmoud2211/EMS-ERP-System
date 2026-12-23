import { router } from 'expo-router';
import { useState } from 'react';
import { useTranslation } from 'react-i18next';

import type { ActionItem, SheetChoice } from '@/components';
import { ROUTES } from '@/config/routes';
import { useRequestTypeChoice } from '@/features/approvals';
import { useDeleteAction } from '@/hooks/useDeleteAction';
import { useRecordAction } from '@/hooks/useRecordAction';
import { goBack } from '@/navigation/goBack';
import { usePermissions } from '@/permissions';

import { quotationsApi, type QuotationRead } from '../api/salesApi';
import { EDITABLE, REVISABLE, STEP_LOOKS, stepsAfter } from '../constants/statuses';
import { AFTER_QUOTATION_CHANGE, QUOTATION } from './useSalesQueries';

interface Act {
  id: string;
  action: 'submit' | 'revise';
  version: number;
  request_type_id?: string | null;
}

/**
 * What the user may do with a quotation besides its approval (D-126): change the current revision
 * and send it for approval, send the approved one to the customer and write down the answer, make
 * a new revision, see the earlier ones, and delete one never sent for approval.
 */
export function useQuotationActions(quotation: QuotationRead | undefined) {
  const { t } = useTranslation();
  const { can, moduleOn } = usePermissions();
  const [choosing, setChoosing] = useState(false);
  const { run } = useRecordAction(
    ({ id, action, ...body }: Act, headers) => quotationsApi.act(id, action, body, headers),
    AFTER_QUOTATION_CHANGE,
  );
  const status = quotation?.status ?? 'draft';
  const changes = quotation?.can_update === true;
  // Without approvals there is nobody to send it to.
  const sendable = changes && EDITABLE.includes(status) && moduleOn('approvals');
  // A returned one keeps its request type.
  const types = useRequestTypeChoice(QUOTATION, sendable && status !== 'returned').options;
  const removing = useDeleteAction({
    send: quotationsApi.remove,
    refresh: AFTER_QUOTATION_CHANGE,
    record: quotation?.can_delete ? quotation : null,
    name: quotation?.number ?? '',
    message: t('sales.deleteMessage'),
    onDeleted: () => goBack(ROUTES.quotations),
  });
  if (!quotation) return { items: [], types: null };
  const { id, version } = quotation;
  const params = { quotationId: id };
  const submit = (requestTypeId: string | null) => {
    setChoosing(false);
    const send: Act = { id, action: 'submit', version, request_type_id: requestTypeId };
    void run({ send, done: t('approvals.records.sent') });
  };
  const items: ActionItem[] = [];
  if (changes && EDITABLE.includes(status)) {
    items.push({
      key: 'edit',
      label: t('sales.actions.edit'),
      icon: 'pencil-outline',
      onPress: () => router.push({ pathname: ROUTES.editQuotation, params }),
    });
  }
  if (sendable) {
    items.push({
      key: 'submit',
      label: t('approvals.records.send'),
      icon: 'send-check-outline',
      onPress: () => (types.length > 0 ? setChoosing(true) : submit(null)),
    });
  }
  for (const step of changes ? stepsAfter(status) : []) {
    items.push({
      key: step,
      label: t(STEP_LOOKS[step].label),
      icon: STEP_LOOKS[step].icon,
      onPress: () => router.push({ pathname: ROUTES.quotationStep, params: { ...params, step } }),
    });
  }
  if (changes && REVISABLE.includes(status)) {
    const send: Act = { id, action: 'revise', version };
    const confirm = {
      title: t('sales.revise.title'),
      message: t('sales.revise.message'),
      confirmLabel: t('sales.actions.revise'),
    };
    items.push({
      key: 'revise',
      label: t('sales.actions.revise'),
      icon: 'file-replace-outline',
      onPress: () => void run({ send, confirm, done: t('sales.done.revised') }),
    });
  }
  // Made into a contract once (D-130): the contract's form says if it already was.
  if (status === 'accepted' && moduleOn('contracts') && can('contracts.create')) {
    items.push({
      key: 'contract',
      label: t('sales.actions.contract'),
      icon: 'file-certificate-outline',
      onPress: () =>
        router.push({ pathname: ROUTES.newCustomerContract, params: { quotationId: id } }),
    });
  }
  if (quotation.revision_no > 1) {
    items.push({
      key: 'revisions',
      label: t('sales.revisions.title'),
      icon: 'history',
      onPress: () => router.push({ pathname: ROUTES.quotationRevisions, params }),
    });
  }
  return {
    items: [...items, ...removing],
    types: {
      visible: choosing,
      onClose: () => setChoosing(false),
      title: t('approvals.records.type'),
      choices: types.map(({ value, label }): SheetChoice<string> => ({ key: value, title: label })),
      onChoose: submit,
    },
  };
}
