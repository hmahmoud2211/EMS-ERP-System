import { router, useLocalSearchParams } from 'expo-router';
import { useMemo } from 'react';
import { useTranslation } from 'react-i18next';

import { useToast } from '@/components';
import { ROUTES } from '@/config/routes';
import { isStepUpCancelled } from '@/hooks/useStepUp';
import { useStepUpMutation } from '@/hooks/useStepUpMutation';
import { usePermissions } from '@/permissions';
import { useApiForm } from '@/validation/useApiForm';

import { type LeadQualify, leadsApi } from '../api/crmApi';
import { createQualifySchema, type QualifyValues } from '../schemas/pipelineSchemas';
import { CREATE, leads, PIPELINE_KEYS } from './useCrmQueries';
import { useCustomerSource } from './useCrmSources';
import { useCrmText } from './useCrmText';
import { useSameCustomer } from './useSameCustomer';
import { useStageChoices } from './useStageChoices';

const FIELDS = ['customer_id', 'title', 'stage_id', 'expected_close_on'] as const;

/** Makes a lead an opportunity: of a customer kept already, or of a new one (D-122). */
export function useQualifyLeadScreen() {
  const { t } = useTranslation();
  const toast = useToast();
  const text = useCrmText();
  const keep = useSameCustomer();
  const { can } = usePermissions();
  const { leadId = '' } = useLocalSearchParams<{ leadId: string }>();
  const allowed = can(CREATE);
  const query = leads.useOne(leadId, allowed);
  const lead = query.data;
  const mutation = useStepUpMutation(
    (body: Omit<LeadQualify, 'allow_same_name'>, headers) =>
      keep((allow, keys) => leadsApi.act(leadId, 'qualify', { ...body, ...allow }, keys), headers),
    PIPELINE_KEYS,
  );
  const values = useMemo(
    (): QualifyValues | undefined =>
      lead && {
        customer_id: lead.customer?.id ?? null,
        title: lead.subject,
        stage_id: null,
        expected_close_on: null,
      },
    [lead],
  );
  const { form, formError, submitWith, unsaved } = useApiForm<QualifyValues>({
    schema: createQualifySchema,
    defaultValues: { customer_id: null, title: '', stage_id: null, expected_close_on: null },
    values,
    apiFields: FIELDS,
  });
  const save = submitWith(async (input) => {
    if (!lead) return;
    const { opportunity } = await mutation.mutateAsync({ ...input, version: lead.version });
    toast(t('crm.leads.done.qualify'));
    if (opportunity) {
      const params = { opportunityId: opportunity.id };
      router.replace({ pathname: ROUTES.opportunity, params });
    }
  }, isStepUpCancelled);
  return {
    screen: {
      title: t('crm.leads.qualify.title'),
      allowed: allowed && lead?.can_qualify !== false,
      loading: lead ? null : query,
      onSave: () => void save(),
      saveLabel: t('crm.leads.actions.qualify'),
      saving: mutation.isPending,
      unsaved,
      formError,
    },
    control: form.control,
    customers: useCustomerSource(),
    customerLabel: text.named(lead?.customer),
    /** The name that a new customer would get. */
    newName: lead?.company_name ?? lead?.contact_name ?? '',
    stages: useStageChoices(allowed).filter(({ outcome }) => outcome === 'open'),
  };
}
