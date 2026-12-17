import { normalDecimal } from '@/components';
import { plainDecimal } from '@/utils/decimals';
import { orNull } from '@/validation/fields';

import type { LeadRead, OpportunityRead } from '../api/crmApi';
import type { StageRead } from '../api/setUpApi';
import type { LeadValues, OpportunityValues, StageValues } from '../schemas/pipelineSchemas';
import { inChargeOf } from './customerValues';
import { NO_MONEY, toMoneyBody, toMoneyInput } from './money';

export const EMPTY_LEAD: LeadValues = {
  subject: '',
  customer_id: null,
  company_name: '',
  contact_name: '',
  job_title: '',
  phone: '',
  email: '',
  city: '',
  source_id: null,
  value: NO_MONEY,
  owner_user_id: null,
  notes: '',
};

export const toLeadValues = (lead: LeadRead): LeadValues => ({
  subject: lead.subject,
  customer_id: lead.customer?.id ?? null,
  company_name: lead.company_name ?? '',
  contact_name: lead.contact_name ?? '',
  job_title: lead.job_title ?? '',
  phone: lead.phone ?? '',
  email: lead.email ?? '',
  city: lead.city ?? '',
  source_id: lead.source?.id ?? null,
  value: toMoneyInput(lead.value),
  owner_user_id: lead.owner?.id ?? null,
  notes: lead.notes ?? '',
});

export const toLeadBody = (values: LeadValues) => ({
  subject: values.subject,
  customer_id: values.customer_id,
  company_name: orNull(values.company_name),
  contact_name: orNull(values.contact_name),
  job_title: orNull(values.job_title),
  phone: orNull(values.phone),
  email: orNull(values.email),
  city: orNull(values.city),
  source_id: values.source_id,
  ...toMoneyBody(values.value),
  ...inChargeOf(values),
  notes: orNull(values.notes),
});

export const EMPTY_OPPORTUNITY: OpportunityValues = {
  title: '',
  customer_id: null,
  contact_id: '',
  stage_id: null,
  value: NO_MONEY,
  probability: '',
  expected_close_on: null,
  source_id: null,
  owner_user_id: null,
  description: '',
};

export const toOpportunityValues = (opportunity: OpportunityRead): OpportunityValues => ({
  title: opportunity.title,
  customer_id: opportunity.customer.id,
  contact_id: opportunity.contact?.id ?? '',
  stage_id: opportunity.stage.id,
  value: toMoneyInput(opportunity.value),
  probability: plainDecimal(opportunity.probability),
  expected_close_on: opportunity.expected_close_on,
  source_id: opportunity.source?.id ?? null,
  owner_user_id: opportunity.owner?.id ?? null,
  description: opportunity.description ?? '',
});

/** `placed` is what only a new one takes: later, its customer stays and its stage is moved. */
export const toOpportunityBody = (values: OpportunityValues) => ({
  placed: { customer_id: values.customer_id ?? '', stage_id: values.stage_id },
  fields: {
    title: values.title,
    contact_id: orNull(values.contact_id),
    ...toMoneyBody(values.value),
    // Left empty, it is as likely as its stage says.
    ...(values.probability.trim() === '' ? {} : { probability: normalDecimal(values.probability) }),
    expected_close_on: values.expected_close_on,
    source_id: values.source_id,
    ...inChargeOf(values),
    description: orNull(values.description),
  },
});
export type OpportunityBody = ReturnType<typeof toOpportunityBody>;

export const EMPTY_STAGE: StageValues = {
  name_en: '',
  name_ar: '',
  outcome: 'open',
  probability: '',
  active: true,
};

export const toStageValues = (stage: StageRead): StageValues => ({
  name_en: stage.name_en ?? '',
  name_ar: stage.name_ar ?? '',
  outcome: stage.outcome,
  probability: plainDecimal(stage.probability),
  active: stage.active,
});

/** What is won is certain, and so is what is lost: the API knows how likely those are. */
export const toStageBody = (values: StageValues) => ({
  name_en: orNull(values.name_en),
  name_ar: orNull(values.name_ar),
  ...(values.outcome === 'open' ? { probability: normalDecimal(values.probability) } : {}),
});
