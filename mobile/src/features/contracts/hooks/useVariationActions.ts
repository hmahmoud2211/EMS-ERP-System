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

import { type VariationDetail, variationsApi } from '../api/contractsApi';
import { ANSWER_LOOKS, VARIATION_ANSWERS, VARIATION_EDITABLE } from '../constants/contractLooks';
import { AFTER_VARIATION_CHANGE, VARIATION } from './useContractQueries';

/**
 * What the user may do with a variation order besides its approval (Workflow G): change it and
 * send it for internal approval, write down the customer's answer to an approved one, open its
 * contract, and delete a draft.
 */
export function useVariationActions(variation: VariationDetail | undefined) {
  const { t } = useTranslation();
  const { moduleOn } = usePermissions();
  const [choosing, setChoosing] = useState(false);
  const { run } = useRecordAction(
    (
      {
        variation: sent,
        ...body
      }: { variation: VariationDetail; version: number; request_type_id: string | null },
      headers,
    ) => variationsApi.act(sent, 'submit', body, headers),
    AFTER_VARIATION_CHANGE,
  );
  const status = variation?.status ?? 'draft';
  const manages = variation?.can_manage === true;
  const editable = manages && VARIATION_EDITABLE.includes(status);
  const sendable = editable && moduleOn('approvals');
  // A returned one keeps its request type.
  const types = useRequestTypeChoice(VARIATION, sendable && status !== 'returned').options;
  const removing = useDeleteAction({
    send: () =>
      variation ? variationsApi.remove(variation.contract_id, variation.id) : Promise.resolve(),
    refresh: AFTER_VARIATION_CHANGE,
    record: manages && status === 'draft' ? (variation ?? null) : null,
    name: variation?.number ?? '',
    message: t('contracts.variations.deleteMessage'),
    onDeleted: () => goBack(ROUTES.contracts),
  });
  if (!variation) return { items: [], types: null };
  const params = { variationId: variation.id };
  const submit = (requestTypeId: string | null) => {
    setChoosing(false);
    const send = { variation, version: variation.version, request_type_id: requestTypeId };
    void run({ send, done: t('approvals.records.sent') });
  };
  const items: ActionItem[] = [];
  if (editable) {
    items.push({
      key: 'edit',
      label: t('contracts.variations.edit'),
      icon: 'pencil-outline',
      onPress: () => router.push({ pathname: ROUTES.editVariation, params }),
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
  for (const answer of status === 'approved' && variation.can_answer ? VARIATION_ANSWERS : []) {
    items.push({
      key: answer,
      label: t(ANSWER_LOOKS[answer].label),
      icon: ANSWER_LOOKS[answer].icon,
      onPress: () =>
        router.push({ pathname: ROUTES.variationAnswer, params: { ...params, answer } }),
    });
  }
  items.push({
    key: 'contract',
    label: t('contracts.variations.openContract'),
    icon: 'file-certificate-outline',
    onPress: () =>
      router.push({
        pathname: ROUTES.customerContract,
        params: { contractId: variation.contract_id },
      }),
  });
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
