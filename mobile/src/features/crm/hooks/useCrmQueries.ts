import { useQuery } from '@tanstack/react-query';
import { useMemo } from 'react';

import { resourceQueries, useInfiniteListQuery, type ListFilters } from '@/api';
import { useLocalizedName } from '@/localization';

import {
  activitiesApi,
  type ContactRead,
  contactsApi,
  customersApi,
  leadsApi,
  opportunitiesApi,
  ratingsApi,
} from '../api/crmApi';

/** The grants of the module (PERMISSIONS §4.3). */
export const VIEW = 'crm.view';
export const CREATE = 'crm.create';
export const UPDATE = 'crm.update';
export const PLAN = 'crm.activities.manage';
export const SET_UP = 'crm.pipeline.manage';

export const customers = resourceQueries('crm-customers', customersApi, { counted: true });
export const leads = resourceQueries('crm-leads', leadsApi, { counted: true });
export const opportunities = resourceQueries('crm-opportunities', opportunitiesApi, {
  counted: true,
});
export const activities = resourceQueries('crm-activities', activitiesApi, { counted: true });

/** What a change of the pipeline shows in: qualifying a lead, for one, makes a customer and an
 * opportunity, and its activities are theirs from then on. */
export const PIPELINE_KEYS = [
  customers.keys.all,
  leads.keys.all,
  opportunities.keys.all,
  activities.keys.all,
] as const;

function contactsQuery(customerId: string) {
  return {
    queryKey: [...customers.keys.detail(customerId), 'contacts'],
    queryFn: ({ signal }: { signal: AbortSignal }) => contactsApi(customerId).all(signal),
  };
}

/** The people to talk to at a customer. */
export function useContactsQuery(customerId: string | null | undefined, enabled = true) {
  const id = customerId ?? '';
  return useQuery({ ...contactsQuery(id), enabled: enabled && id !== '' });
}

/** One of them, from the customer's list. */
export function useContactQuery(customerId: string, contactId: string, enabled: boolean) {
  return useQuery({
    ...contactsQuery(customerId),
    enabled,
    select: (contacts): ContactRead => {
      const contact = contacts.find(({ id }) => id === contactId);
      if (!contact) throw new Error('The contact is gone.');
      return contact;
    },
  });
}

/** What a customer answered when it was asked how satisfied it is, the latest first. */
export function useRatingsQuery(customerId: string, enabled: boolean) {
  return useInfiniteListQuery({
    queryKey: [...customers.keys.detail(customerId), 'ratings'],
    fetchPage: (request) => ratingsApi(customerId).list('', request),
    enabled: enabled && customerId !== '',
  });
}

/** Each stage with how many opportunities are in it, and what they are worth. */
export function usePipelineQuery(enabled: boolean, filters: ListFilters = {}) {
  return useQuery({
    queryKey: [...opportunities.keys.lists(), 'summary', filters],
    queryFn: ({ signal }) => opportunitiesApi.summary(filters, signal),
    enabled,
  });
}

/** An opportunity's way through the pipeline, the last step first. */
export function useStepsQuery(opportunityId: string, enabled: boolean) {
  return useQuery({
    queryKey: [...opportunities.keys.detail(opportunityId), 'steps'],
    queryFn: ({ signal }) => opportunitiesApi.steps(opportunityId, signal),
    enabled: enabled && opportunityId !== '',
  });
}

/** Customers to pick from: those in use, by name and number. */
export function useCustomerSource() {
  const name = useLocalizedName();
  return useMemo(
    () =>
      customers.source(
        (item) => ({
          id: item.id,
          label: name(item.name_en, item.name_ar),
          description: item.number,
        }),
        { status: 'active' },
      ),
    [name],
  );
}

/** A customer's open opportunities to pick from, by title and number, for a quotation (D-126). */
export function useOpportunitySource(customerId: string | null) {
  return useMemo(
    () =>
      opportunities.source(
        (item) => ({ id: item.id, label: item.title, description: item.number }),
        {
          outcome: 'open',
          customer_id: customerId ?? '',
        },
      ),
    [customerId],
  );
}
