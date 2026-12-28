import { router } from 'expo-router';
import { useState } from 'react';
import { useTranslation } from 'react-i18next';

import type { ActionItem, SheetChoice } from '@/components';
import { ROUTES } from '@/config/routes';
import { useRequestTypeChoice } from '@/features/approvals';
import { useDeleteAction } from '@/hooks/useDeleteAction';
import { useProjectOffer } from '@/hooks/useProjectOffer';
import { useRecordAction } from '@/hooks/useRecordAction';
import { goBack } from '@/navigation/goBack';
import { usePermissions } from '@/permissions';

import { type ContractRead, contractsApi } from '../api/contractsApi';
import { EDITABLE, STEP_LOOKS, stepsAfter } from '../constants/contractLooks';
import { AFTER_CONTRACT_CHANGE, CONTRACT } from './useContractQueries';

interface Submit {
  id: string;
  version: number;
  request_type_id: string | null;
}

/**
 * What the user may do with a contract besides its approval (D-130): change its terms and send it
 * for approval, sign it, complete it, or terminate it, start the project that carries it out, open what it was made
 * from, and delete one never approved.
 */
export function useContractActions(contract: ContractRead | undefined) {
  const { t } = useTranslation();
  const { can, moduleOn } = usePermissions();
  const projectOffer = useProjectOffer();
  const [choosing, setChoosing] = useState(false);
  const { run } = useRecordAction(
    ({ id, ...body }: Submit, headers) => contractsApi.act(id, 'submit', body, headers),
    AFTER_CONTRACT_CHANGE,
  );
  const status = contract?.status ?? 'draft';
  const changes = contract?.can_update === true;
  // Without approvals there is nobody to send it to.
  const sendable = changes && EDITABLE.includes(status) && moduleOn('approvals');
  // A returned one keeps its request type.
  const types = useRequestTypeChoice(CONTRACT, sendable && status !== 'returned').options;
  const removing = useDeleteAction({
    send: contractsApi.remove,
    refresh: AFTER_CONTRACT_CHANGE,
    record: contract?.can_delete ? contract : null,
    name: contract?.number ?? '',
    message: t('contracts.deleteMessage'),
    onDeleted: () => goBack(ROUTES.contracts),
  });
  if (!contract) return { items: [], types: null };
  const { id, version, source } = contract;
  const params = { contractId: id };
  const submit = (requestTypeId: string | null) => {
    setChoosing(false);
    void run({
      send: { id, version, request_type_id: requestTypeId },
      done: t('approvals.records.sent'),
    });
  };
  const items: ActionItem[] = [];
  if (changes && EDITABLE.includes(status)) {
    items.push({
      key: 'edit',
      label: t('contracts.actions.edit'),
      icon: 'pencil-outline',
      onPress: () => router.push({ pathname: ROUTES.editContract, params }),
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
      destructive: step === 'terminate',
      onPress: () => router.push({ pathname: ROUTES.contractStep, params: { ...params, step } }),
    });
  }
  if (status === 'active') items.push(...projectOffer(id));
  if (source.quotation_id && moduleOn('sales') && can('sales.view')) {
    const quotationId = source.quotation_id;
    items.push({
      key: 'quotation',
      label: t('contracts.actions.quotation'),
      icon: 'file-document-multiple-outline',
      onPress: () => router.push({ pathname: ROUTES.quotation, params: { quotationId } }),
    });
  }
  if (source.tender_id && moduleOn('tenders') && can('tenders.view')) {
    const tenderId = source.tender_id;
    items.push({
      key: 'tender',
      label: t('contracts.actions.tender'),
      icon: 'gavel',
      onPress: () => router.push({ pathname: ROUTES.tender, params: { tenderId } }),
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
