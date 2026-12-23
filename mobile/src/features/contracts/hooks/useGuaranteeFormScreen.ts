import { useLocalSearchParams } from 'expo-router';
import { useEffect, useMemo } from 'react';
import { useTranslation } from 'react-i18next';

import type { ActionItem, SelectOption } from '@/components';
import { useCurrencyOptions } from '@/features/settings';
import { useDeleteAction } from '@/hooks/useDeleteAction';
import { useRecordAction } from '@/hooks/useRecordAction';
import { useRecordForm } from '@/hooks/useRecordForm';
import { goBack } from '@/navigation/goBack';

import { contractsApi, type GuaranteeCreate, type GuaranteeRead } from '../api/contractsApi';
import { GUARANTEE_KIND_LABELS, GUARANTEE_KINDS } from '../constants/contractLooks';
import { createGuaranteeSchema, type GuaranteeValues } from '../schemas/contractSchemas';
import { changedPart } from '../utils/contractParts';
import { emptyGuarantee, toGuaranteeBody, toGuaranteeValues } from '../utils/contractValues';
import { AFTER_CONTRACT_CHANGE, contracts, UPDATE, useGuaranteeQuery } from './useContractQueries';

const FIELDS = Object.keys(emptyGuarantee('')) as (keyof GuaranteeValues)[];

/** A bank guarantee given for a contract (D-130): its bank, amount, days, and reminder. Once the
 * customer gives it back it is released, and changes no more. */
export function useGuaranteeFormScreen() {
  const { t } = useTranslation();
  const { contractId = '' } = useLocalSearchParams<{ contractId: string }>();
  const contract = contracts.useOne(contractId, contractId !== '').data;
  const currency = contract?.currency_code ?? '';
  const { form, record, screen } = useRecordForm({
    param: 'guaranteeId',
    permissions: { create: UPDATE, update: UPDATE },
    useRecord: (id, enabled) => useGuaranteeQuery(contractId, id, enabled),
    send: {
      create: async (body: GuaranteeCreate) => {
        const changed = await contractsApi.addGuarantee(contractId, body);
        return changedPart(changed.guarantees, contract?.guarantees ?? []);
      },
      update: async (id: string, body: GuaranteeCreate & { version: number }) => {
        const changed = await contractsApi.changeGuarantee(contractId, id, body);
        return changedPart(changed.guarantees, [], id);
      },
    },
    refresh: AFTER_CONTRACT_CHANGE,
    schema: createGuaranteeSchema,
    empty: emptyGuarantee(currency),
    toValues: toGuaranteeValues,
    toBody: toGuaranteeBody,
    apiFields: FIELDS,
    titles: {
      create: 'contracts.guarantees.new',
      update: 'contracts.guarantees.edit',
      created: 'records.done.created',
      saved: 'records.done.saved',
    },
  });
  // A new one is in the contract's currency, known once the contract has loaded.
  const { getValues, setValue } = form;
  useEffect(() => {
    if (currency && getValues('currency_code') === '') setValue('currency_code', currency);
  }, [currency, getValues, setValue]);
  const active = record?.status !== 'released';
  const release = useRecordAction(
    ({ id, version }: Pick<GuaranteeRead, 'id' | 'version'>) =>
      contractsApi.releaseGuarantee(contractId, id, { version }),
    AFTER_CONTRACT_CHANGE,
  );
  const removing = useDeleteAction({
    send: (id) => contractsApi.removeGuarantee(contractId, id),
    refresh: AFTER_CONTRACT_CHANGE,
    record: record ?? null,
    name: record ? t(GUARANTEE_KIND_LABELS[record.kind]) : '',
    message: t('contracts.guarantees.deleteMessage'),
    onDeleted: () => goBack(),
  });
  const releasing: ActionItem[] =
    record && active
      ? [
          {
            key: 'release',
            label: t('contracts.guarantees.release'),
            icon: 'archive-outline',
            onPress: () =>
              void release
                .run({
                  send: record,
                  confirm: {
                    title: t('contracts.guarantees.releaseTitle'),
                    message: t('contracts.guarantees.releaseMessage'),
                    confirmLabel: t('contracts.guarantees.release'),
                  },
                  done: t('contracts.guarantees.released'),
                })
                .then((worked) => worked && goBack()),
          },
        ]
      : [];
  const currencies = useCurrencyOptions(screen.allowed);
  const chosen = record?.amount.currency ?? currency;
  return {
    screen: { ...screen, actions: [...releasing, ...removing], readOnly: !active },
    control: form.control,
    kinds: GUARANTEE_KINDS.map((kind) => ({ value: kind, label: t(GUARANTEE_KIND_LABELS[kind]) })),
    currencies: useMemo((): SelectOption[] => {
      const options = currencies ?? [];
      const kept = !chosen || options.some(({ value }) => value === chosen);
      return kept ? options : [{ value: chosen, label: chosen }, ...options];
    }, [currencies, chosen]),
  };
}
