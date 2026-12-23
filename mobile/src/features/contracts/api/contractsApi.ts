import { apiClient, resourceApi, type Schema } from '@/api';
import type { ActionHeaders } from '@/hooks/useActionKey';

export type ContractListItem = Schema<'CustomerContractListItem'>;
export type ContractRead = Schema<'CustomerContractRead'>;
export type ContractCreate = Schema<'CustomerContractCreate'>;
export type ContractUpdate = Schema<'CustomerContractUpdate'>;
export type ContractStatus = Schema<'ContractStatus'>;
export type MilestoneRead = Schema<'MilestoneRead'>;
export type MilestoneCreate = Schema<'MilestoneCreate'>;
export type MilestoneUpdate = Schema<'MilestoneUpdate'>;
export type GuaranteeRead = Schema<'GuaranteeRead'>;
export type GuaranteeKind = Schema<'GuaranteeKind'>;
export type GuaranteeCreate = Schema<'GuaranteeCreate'>;
export type GuaranteeUpdate = Schema<'GuaranteeUpdate'>;
export type AmendmentRead = Schema<'AmendmentRead'>;
export type VariationRead = Schema<'VariationRead'>;
export type VariationDetail = Schema<'VariationDetail'>;
export type VariationStatus = Schema<'VariationStatus'>;
export type VariationCreate = Schema<'VariationCreate'>;
export type VariationUpdate = Schema<'VariationUpdate'>;

const one = (id: string) => `/contracts/${encodeURIComponent(id)}`;
const part = (id: string, kind: 'milestones' | 'guarantees' | 'variations', partId?: string) =>
  `${one(id)}/${kind}${partId ? `/${encodeURIComponent(partId)}` : ''}`;

/** Contracts (D-130), their milestones and guarantees. Every change of a part answers with the
 * whole contract. Used only through this feature's hooks (Rule §8). */
export const contractsApi = {
  ...resourceApi<ContractListItem, ContractRead, ContractCreate, ContractUpdate>('/contracts'),
  async addMilestone(id: string, body: MilestoneCreate): Promise<ContractRead> {
    const { data } = await apiClient.post<ContractRead>(part(id, 'milestones'), body);
    return data;
  },
  async changeMilestone(id: string, milestoneId: string, body: MilestoneUpdate) {
    const url = part(id, 'milestones', milestoneId);
    const { data } = await apiClient.patch<ContractRead>(url, body);
    return data;
  },
  async removeMilestone(id: string, milestoneId: string): Promise<void> {
    await apiClient.delete(part(id, 'milestones', milestoneId));
  },
  async addGuarantee(id: string, body: GuaranteeCreate): Promise<ContractRead> {
    const { data } = await apiClient.post<ContractRead>(part(id, 'guarantees'), body);
    return data;
  },
  async changeGuarantee(id: string, guaranteeId: string, body: GuaranteeUpdate) {
    const url = part(id, 'guarantees', guaranteeId);
    const { data } = await apiClient.patch<ContractRead>(url, body);
    return data;
  },
  /** Given back by the customer, on a day. */
  async releaseGuarantee(id: string, guaranteeId: string, body: Schema<'GuaranteeRelease'>) {
    const url = `${part(id, 'guarantees', guaranteeId)}/actions/release`;
    const { data } = await apiClient.post<ContractRead>(url, body);
    return data;
  },
  async removeGuarantee(id: string, guaranteeId: string): Promise<void> {
    await apiClient.delete(part(id, 'guarantees', guaranteeId));
  },
};

type VariationAction = 'submit' | 'withdraw' | 'accept' | 'decline';

/** A contract's variation orders (Workflow G): listed with the contract, each read on its own,
 * as its approvers do. */
export const variationsApi = {
  async list(contractId: string, signal?: AbortSignal): Promise<VariationRead[]> {
    const { data } = await apiClient.get<VariationRead[]>(part(contractId, 'variations'), {
      signal,
    });
    return data;
  },
  async get(variationId: string, signal?: AbortSignal): Promise<VariationDetail> {
    const url = `/contract-variations/${encodeURIComponent(variationId)}`;
    const { data } = await apiClient.get<VariationDetail>(url, { signal });
    return data;
  },
  async create(contractId: string, body: VariationCreate): Promise<VariationDetail> {
    const { data } = await apiClient.post<VariationDetail>(part(contractId, 'variations'), body);
    return data;
  },
  async update(contractId: string, variationId: string, body: VariationUpdate) {
    const url = part(contractId, 'variations', variationId);
    const { data } = await apiClient.patch<VariationDetail>(url, body);
    return data;
  },
  async remove(contractId: string, variationId: string): Promise<void> {
    await apiClient.delete(part(contractId, 'variations', variationId));
  },
  async act(
    variation: Pick<VariationRead, 'id' | 'contract_id'>,
    action: VariationAction,
    body: object,
    headers?: ActionHeaders,
  ): Promise<VariationDetail> {
    const url = `${part(variation.contract_id, 'variations', variation.id)}/actions/${action}`;
    const { data } = await apiClient.post<VariationDetail>(url, body, { headers });
    return data;
  },
};
