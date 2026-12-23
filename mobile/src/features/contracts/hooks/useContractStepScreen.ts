import type { TFunction } from 'i18next';
import { useLocalSearchParams } from 'expo-router';
import { useCallback } from 'react';
import { useTranslation } from 'react-i18next';

import { useToast } from '@/components';
import { isStepUpCancelled } from '@/hooks/useStepUp';
import { useStepUpMutation } from '@/hooks/useStepUpMutation';
import { useToday } from '@/hooks/useToday';
import { goBack } from '@/navigation/goBack';
import { usePermissions } from '@/permissions';
import { useApiForm } from '@/validation/useApiForm';

import { type ContractRead, contractsApi } from '../api/contractsApi';
import {
  CONTRACT_STEPS,
  type ContractStep,
  STEP_LOOKS,
  stepsAfter,
} from '../constants/contractLooks';
import { createStepSchema, type StepValues } from '../schemas/contractSchemas';
import { AFTER_CONTRACT_CHANGE, contracts, UPDATE } from './useContractQueries';

/** The field each step's day goes in, as the API has it. */
const DAY_FIELD = {
  sign: 'signed_on',
  complete: 'completed_on',
  terminate: 'terminated_on',
} as const;

/** The first day a step may be on: not before the approval, nor before the signing. */
function earliest(contract: ContractRead | undefined, step: ContractStep) {
  if (!contract) return undefined;
  const approved = contract.approved_at?.slice(0, 10);
  if (step === 'sign') return approved;
  return contract.signed_on ?? approved;
}

/**
 * Writes down what happened to an approved contract (D-130): the day it was signed by both, the
 * day what it says was done, from which its warranty runs, or the day it was terminated and why.
 * Days default to today and can't be after it.
 */
export function useContractStepScreen() {
  const { t } = useTranslation();
  const toast = useToast();
  const today = useToday();
  const { can } = usePermissions();
  const params = useLocalSearchParams<{ contractId: string; step?: string }>();
  const contractId = params.contractId ?? '';
  const step = CONTRACT_STEPS.find((each) => each === params.step) ?? 'sign';
  const query = contracts.useOne(contractId, can(UPDATE));
  const contract = query.data;
  const mutation = useStepUpMutation(
    (body: Record<string, unknown>, headers) => contractsApi.act(contractId, step, body, headers),
    AFTER_CONTRACT_CHANGE,
  );
  const { form, formError, submitWith, unsaved } = useApiForm<StepValues>({
    schema: useCallback((tr: TFunction) => createStepSchema(tr, step), [step]),
    defaultValues: { day: today, reason: '' },
    // The API names its day by the step (`signed_on`), so a problem with it shows above Save.
    apiFields: ['reason'],
  });
  const save = submitWith(async (values) => {
    if (!contract) return;
    const reason = step === 'terminate' ? { reason: values.reason.trim() } : {};
    await mutation.mutateAsync({
      version: contract.version,
      [DAY_FIELD[step]]: values.day,
      ...reason,
    });
    toast(t(STEP_LOOKS[step].done));
    goBack();
  }, isStepUpCancelled);
  return {
    screen: {
      title: t(STEP_LOOKS[step].label),
      allowed: can(UPDATE) && contract?.can_update !== false,
      loading: contract ? null : query,
      // Only while the step is still open: the page offers it just then.
      readOnly: contract !== undefined && !stepsAfter(contract.status).includes(step),
      onSave: () => void save(),
      saveLabel: t(STEP_LOOKS[step].label),
      saving: mutation.isPending,
      unsaved,
      formError,
    },
    control: form.control,
    step,
    name: contract ? `${contract.number} · ${contract.title}` : '',
    earliest: earliest(contract, step),
    today,
  };
}
