import { useLocalSearchParams } from 'expo-router';
import { useWatch } from 'react-hook-form';
import { useTranslation } from 'react-i18next';

import { useToast } from '@/components';
import { isStepUpCancelled } from '@/hooks/useStepUp';
import { useStepUpMutation } from '@/hooks/useStepUpMutation';
import { goBack } from '@/navigation/goBack';
import { usePermissions } from '@/permissions';
import { useApiForm } from '@/validation/useApiForm';

import { rfqsApi } from '../api/purchasingApi';
import { type AskValues, createAskSchema } from '../schemas/requestSchemas';
import { AFTER_RFQ_CHANGE, MANAGE_RFQS, useSupplierContactsQuery } from './useProcurementQueries';
import { useProcurementSources } from './useProcurementSources';

const START: AskValues = { supplier_id: null, contact_id: '' };

/** Asks one more supplier to quote, and somebody there if it is known whom. */
export function useAskSupplierScreen() {
  const { t } = useTranslation();
  const toast = useToast();
  const { rfqId = '' } = useLocalSearchParams<{ rfqId: string }>();
  const mutation = useStepUpMutation(
    (body: { supplier_id: string; contact_id: string | null }, headers) =>
      rfqsApi.ask(rfqId, body, headers),
    AFTER_RFQ_CHANGE,
  );
  const { form, formError, submitWith, unsaved } = useApiForm<AskValues>({
    schema: createAskSchema,
    defaultValues: START,
    apiFields: ['supplier_id', 'contact_id'],
  });
  const { control, setValue } = form;
  const supplierId = useWatch({ control, name: 'supplier_id' });
  const contacts = useSupplierContactsQuery(supplierId).data ?? [];
  const save = submitWith(async (values) => {
    await mutation.mutateAsync({
      supplier_id: values.supplier_id ?? '',
      contact_id: values.contact_id || null,
    });
    toast(t('procurement.rfqs.ask.done'));
    goBack();
  }, isStepUpCancelled);
  return {
    screen: {
      title: t('procurement.rfqs.ask.title'),
      allowed: usePermissions().can(MANAGE_RFQS),
      onSave: () => void save(),
      saveLabel: t('procurement.rfqs.ask.save'),
      saving: mutation.isPending,
      unsaved,
      formError,
    },
    control,
    suppliers: useProcurementSources().suppliers,
    /** A contact is one supplier's. */
    onSupplier: () => setValue('contact_id', ''),
    contacts: [
      { value: '', label: t('procurement.rfqs.ask.anyone') },
      ...contacts
        .filter(({ active }) => active)
        .map(({ id, name, job_title: job }) => ({
          value: id,
          label: name,
          description: job ?? undefined,
        })),
    ],
  };
}
