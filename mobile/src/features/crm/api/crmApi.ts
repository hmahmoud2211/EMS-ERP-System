import { apiClient, resourceApi, type Schema, type ListFilters } from '@/api';

export type CustomerListItem = Schema<'CustomerListItem'>;
export type CustomerRead = Schema<'CustomerRead'>;
export type CustomerSummary = Schema<'CustomerSummary'>;
export type CustomerKind = Schema<'CustomerKind'>;
export type ContactRead = Schema<'ContactRead'>;
export type RatingRead = Schema<'RatingRead'>;
export type LeadListItem = Schema<'LeadListItem'>;
export type LeadRead = Schema<'LeadRead'>;
export type LeadStatus = Schema<'LeadStatus'>;
export type LeadQualify = Schema<'LeadQualify'>;
export type OpportunityListItem = Schema<'OpportunityListItem'>;
export type OpportunityRead = Schema<'OpportunityRead'>;
export type OpportunityMove = Schema<'OpportunityMove'>;
export type PipelineSummary = Schema<'PipelineSummary'>;
export type StageTotals = Schema<'StageTotals'>;
export type StageChange = Schema<'StageChangeRead'>;
export type ActivityRead = Schema<'ActivityRead'>;
export type ActivityKind = Schema<'ActivityKind'>;
export type Money = Schema<'Money'>;
/** A segment, a lead source, or a reason for losing, as a record names it. */
export type EntrySummary = NonNullable<CustomerListItem['segment']>;

/** Customers (D-121), and what else the user may see of the pipeline (D-122). Used only through
 * this feature's hooks (Rule §8). */
export const customersApi = resourceApi<
  CustomerListItem,
  CustomerRead,
  Schema<'CustomerCreate'>,
  Schema<'CustomerUpdate'>
>('/customers');

const ofCustomer = (customerId: string, part: string) =>
  `/customers/${encodeURIComponent(customerId)}/${part}`;

/** The people to talk to at a customer. They come all together, the primary one first. */
export function contactsApi(customerId: string) {
  const url = ofCustomer(customerId, 'contacts');
  return {
    ...resourceApi<ContactRead, ContactRead, Schema<'ContactCreate'>, Schema<'ContactUpdate'>>(url),
    async all(signal?: AbortSignal): Promise<ContactRead[]> {
      const { data } = await apiClient.get<Schema<'ContactList'>>(url, { signal });
      return data.items;
    },
  };
}

/** What a customer answered when it was asked how satisfied it is, the latest first. */
export const ratingsApi = (customerId: string) =>
  resourceApi<RatingRead, RatingRead, Schema<'RatingCreate'>, never>(
    ofCustomer(customerId, 'ratings'),
  );

export const leadsApi = resourceApi<
  LeadListItem,
  LeadRead,
  Schema<'LeadCreate'>,
  Schema<'LeadUpdate'>
>('/leads');

type Headers = Record<string, string>;

export const opportunitiesApi = {
  ...resourceApi<
    OpportunityListItem,
    OpportunityRead,
    Schema<'OpportunityCreate'>,
    Schema<'OpportunityUpdate'>
  >('/opportunities'),
  /** How many are in each stage, and what they are worth, over what the filters leave. */
  async summary(filters: ListFilters, signal?: AbortSignal): Promise<PipelineSummary> {
    const config = { params: filters, signal };
    const { data } = await apiClient.get<PipelineSummary>('/opportunities/summary', config);
    return data;
  },
  async move(id: string, body: OpportunityMove, headers?: Headers): Promise<OpportunityRead> {
    const url = `/opportunities/${encodeURIComponent(id)}/actions/move`;
    const { data } = await apiClient.post<OpportunityRead>(url, body, { headers });
    return data;
  },
  async steps(id: string, signal?: AbortSignal): Promise<StageChange[]> {
    const url = `/opportunities/${encodeURIComponent(id)}/stage-changes`;
    const { data } = await apiClient.get<Schema<'StageChangeList'>>(url, { signal });
    return data.items;
  },
};

/** Calls, meetings, and follow-ups, with what came of them. */
export const activitiesApi = resourceApi<
  ActivityRead,
  ActivityRead,
  Schema<'ActivityCreate'>,
  Schema<'ActivityUpdate'>
>('/crm-activities');
