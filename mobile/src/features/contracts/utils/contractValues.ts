import { normalDecimal } from '@/components';
import { plainDecimal } from '@/utils/decimals';
import { orNull, toWholeNumber } from '@/validation/fields';

import type {
  ContractCreate,
  ContractRead,
  ContractUpdate,
  GuaranteeCreate,
  GuaranteeRead,
  MilestoneCreate,
  MilestoneRead,
} from '../api/contractsApi';
import type {
  ContractValues,
  ConvertValues,
  GuaranteeValues,
  MilestoneValues,
} from '../schemas/contractSchemas';

/** A new contract's source, from the route of the quotation's or the tender's page. */
export function emptyConvert(source: { quotationId?: string; tenderId?: string }): ConvertValues {
  return {
    source: source.tenderId ? 'tender' : 'quotation',
    quotation_id: source.quotationId ?? null,
    tender_id: source.tenderId ?? null,
    title: '',
    owner_user_id: null,
    starts_on: null,
    ends_on: null,
  };
}

/** One of the two sources, and what isn't left to it. */
export function toConvertBody(values: ConvertValues): ContractCreate {
  const source =
    values.source === 'quotation'
      ? { quotation_id: values.quotation_id }
      : { tender_id: values.tender_id };
  return {
    ...source,
    title: orNull(values.title),
    ...(values.owner_user_id === null ? {} : { owner_user_id: values.owner_user_id }),
    starts_on: values.starts_on,
    ends_on: values.ends_on,
  };
}

/** A contract's terms in the form's fields. */
export function toContractValues(contract: ContractRead): ContractValues {
  const reminder = contract.warranty_remind_days_before;
  return {
    title: contract.title,
    owner_user_id: contract.owner?.id ?? null,
    value: plainDecimal(contract.value.amount),
    starts_on: contract.starts_on,
    ends_on: contract.ends_on,
    advance_percent: plainDecimal(contract.advance_percent),
    retention_percent: plainDecimal(contract.retention_percent),
    warranty_months: String(contract.warranty_months),
    warranty_remind_days_before: reminder === null ? '' : String(reminder),
    payment_terms: contract.payment_terms ?? '',
  };
}

/** The form has checked every number, so each is sent as the API takes it. */
export function toContractBody(values: ContractValues): Omit<ContractUpdate, 'version'> {
  return {
    title: values.title,
    ...(values.owner_user_id === null ? {} : { owner_user_id: values.owner_user_id }),
    value: normalDecimal(values.value),
    starts_on: values.starts_on,
    ends_on: values.ends_on,
    advance_percent: normalDecimal(values.advance_percent),
    retention_percent: normalDecimal(values.retention_percent),
    warranty_months: toWholeNumber(values.warranty_months) ?? 0,
    warranty_remind_days_before: toWholeNumber(values.warranty_remind_days_before),
    payment_terms: orNull(values.payment_terms),
  };
}

export const EMPTY_MILESTONE: MilestoneValues = { title: '', amount: '', due_on: null };

export const toMilestoneValues = (milestone: MilestoneRead): MilestoneValues => ({
  title: milestone.title,
  amount: plainDecimal(milestone.amount),
  due_on: milestone.due_on,
});

export const toMilestoneBody = (values: MilestoneValues): MilestoneCreate => ({
  title: values.title,
  amount: normalDecimal(values.amount),
  due_on: values.due_on,
});

export const emptyGuarantee = (currency: string): GuaranteeValues => ({
  kind: 'performance',
  issuer: '',
  reference: '',
  amount: '',
  currency_code: currency,
  issued_on: null,
  expires_on: null,
  remind_days_before: '',
  note: '',
});

export function toGuaranteeValues(guarantee: GuaranteeRead): GuaranteeValues {
  const reminder = guarantee.remind_days_before;
  return {
    kind: guarantee.kind,
    issuer: guarantee.issuer,
    reference: guarantee.reference ?? '',
    amount: plainDecimal(guarantee.amount.amount),
    currency_code: guarantee.amount.currency,
    issued_on: guarantee.issued_on,
    expires_on: guarantee.expires_on,
    remind_days_before: reminder === null ? '' : String(reminder),
    note: guarantee.note ?? '',
  };
}

export const toGuaranteeBody = (values: GuaranteeValues): GuaranteeCreate => ({
  kind: values.kind,
  issuer: values.issuer,
  reference: orNull(values.reference),
  amount: normalDecimal(values.amount),
  currency_code: values.currency_code,
  issued_on: values.issued_on,
  expires_on: values.expires_on,
  remind_days_before: toWholeNumber(values.remind_days_before),
  note: orNull(values.note),
});
