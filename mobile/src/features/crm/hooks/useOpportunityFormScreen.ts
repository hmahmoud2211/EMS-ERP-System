import { router, useLocalSearchParams } from 'expo-router';
import { useMemo } from 'react';
import { useWatch } from 'react-hook-form';

import { ROUTES } from '@/config/routes';
import { type ActionHeaders } from '@/hooks/useActionKey';
import { useRecordForm } from '@/hooks/useRecordForm';

import { opportunitiesApi, type OpportunityRead } from '../api/crmApi';
import { createOpportunitySchema, type OpportunityValues } from '../schemas/pipelineSchemas';
import {
  EMPTY_OPPORTUNITY,
  type OpportunityBody,
  toOpportunityBody,
  toOpportunityValues,
} from '../utils/pipelineValues';
import { useContactOptions } from './useContactOptions';
import { CREATE, customers, opportunities, PIPELINE_KEYS, UPDATE } from './useCrmQueries';
import { useCustomerSource } from './useCrmSources';
import { useCrmText } from './useCrmText';
import { useCurrencyCodes } from './useCurrencyCodes';
import { useOwnerChoice } from './useOwnerChoice';
import { useEntrySource } from './useSetUpQueries';
import { useStageChoices } from './useStageChoices';

const FIELDS = (Object.keys(EMPTY_OPPORTUNITY) as (keyof OpportunityValues)[]).filter(
  (field) => field !== 'value',
);

// It keeps its customer, and its stage changes by moving it.
const send = {
  create: ({ placed, fields }: OpportunityBody, headers?: ActionHeaders) =>
    opportunitiesApi.create({ ...placed, ...fields }, headers),
  update: (id: string, { fields, version }: OpportunityBody & { version: number }) =>
    opportunitiesApi.update(id, { ...fields, version }),
};

/** A new opportunity opens in the form's place; an edited one is under it already. */
function afterSave(opportunity: OpportunityRead, created: boolean) {
  if (!created && router.canGoBack()) router.back();
  else router.replace({ pathname: ROUTES.opportunity, params: { opportunityId: opportunity.id } });
}

/** A new opportunity, of a customer where it was started from one's page, or one's details. */
export function useOpportunityFormScreen() {
  const text = useCrmText();
  const { customerId } = useLocalSearchParams<{ customerId?: string }>();
  const { form, record, editing, screen } = useRecordForm({
    param: 'opportunityId',
    permissions: { create: CREATE, update: UPDATE },
    useRecord: opportunities.useOne,
    send,
    refresh: PIPELINE_KEYS,
    schema: createOpportunitySchema,
    empty: useMemo(() => ({ ...EMPTY_OPPORTUNITY, customer_id: customerId ?? null }), [customerId]),
    toValues: toOpportunityValues,
    toBody: toOpportunityBody,
    apiFields: FIELDS,
    titles: {
      create: 'crm.opportunities.new',
      update: 'crm.opportunities.edit',
      created: 'records.done.created',
      saved: 'records.done.saved',
    },
    onSaved: afterSave,
  });
  const { control } = form;
  const [customer, contact] = useWatch({ control, name: ['customer_id', 'contact_id'] });
  const startedFrom = customers.useOne(customerId).data;
  return {
    screen,
    fields: {
      control,
      editing,
      customers: useCustomerSource(),
      customerLabel: text.named(record ? record.customer : startedFrom),
      /** A contact belongs to one customer. */
      onCustomer: () => form.setValue('contact_id', ''),
      contacts: useContactOptions(customer, contact),
      stages: useStageChoices(screen.allowed && !editing).filter(
        ({ outcome }) => outcome === 'open',
      ),
      currencies: useCurrencyCodes(screen.allowed, record?.value?.currency),
      sources: useEntrySource('sources'),
      sourceLabel: text.named(record?.source),
      owner: useOwnerChoice(editing ? UPDATE : CREATE, record?.owner),
    },
  };
}
export type OpportunityFieldsProps = ReturnType<typeof useOpportunityFormScreen>['fields'];
