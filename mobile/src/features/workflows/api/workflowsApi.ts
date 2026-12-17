import { apiClient, resourceApi, type Schema } from '@/api';

export type WorkflowRead = Schema<'WorkflowDefinitionRead'>;
export type VersionListItem = Schema<'WorkflowVersionListItem'>;
export type VersionRead = Schema<'WorkflowVersionRead'>;
export type StepRead = Schema<'StepRead'>;
export type StepWrite = Schema<'StepWrite'>;
export type ApprovalCatalog = Schema<'ApprovalCatalog'>;
export type RequestTypeRead = Schema<'RequestTypeRead'>;

type Headers = Record<string, string>;

/** Who approves what (D-089): each workflow routes one kind of record. Used only through this
 * feature's hooks (Rule §8). */
export const workflowsApi = resourceApi<
  WorkflowRead,
  WorkflowRead,
  Schema<'WorkflowDefinitionCreate'>,
  Schema<'WorkflowDefinitionUpdate'>
>('/workflow-definitions', 'code');

const version = (id: string) => `/workflow-versions/${encodeURIComponent(id)}`;
const versionsOf = (workflowId: string) =>
  `/workflow-definitions/${encodeURIComponent(workflowId)}/versions`;

/** A workflow's versions: a draft is edited, then published for good. */
export const workflowVersionsApi = {
  async list(workflowId: string, signal?: AbortSignal): Promise<VersionListItem[]> {
    const { data } = await apiClient.get<VersionListItem[]>(versionsOf(workflowId), { signal });
    return data;
  },
  /** A new draft, with the published version's steps if there is one. */
  async createDraft(workflowId: string, headers: Headers): Promise<VersionListItem> {
    const url = versionsOf(workflowId);
    const { data } = await apiClient.post<VersionListItem>(url, undefined, { headers });
    return data;
  },
  async get(id: string, signal?: AbortSignal): Promise<VersionRead> {
    const { data } = await apiClient.get<VersionRead>(version(id), { signal });
    return data;
  },
  async replaceSteps(id: string, steps: StepWrite[]): Promise<VersionRead> {
    const { data } = await apiClient.put<VersionRead>(`${version(id)}/steps`, { steps });
    return data;
  },
  /** `withoutApproval` for one with no steps, which approves as soon as it is asked (D-111). */
  async publish(id: string, withoutApproval: boolean, headers: Headers): Promise<VersionRead> {
    const url = `${version(id)}/actions/publish`;
    const body = { without_approval: withoutApproval };
    const { data } = await apiClient.post<VersionRead>(url, body, { headers });
    return data;
  },
};

/** What a workflow may use: the kinds of records, the ways to find an approver, and the roles. */
export async function fetchApprovalCatalog(signal?: AbortSignal): Promise<ApprovalCatalog> {
  const { data } = await apiClient.get<ApprovalCatalog>('/approval-catalog', { signal });
  return data;
}

/** What people may ask for: a form to fill in, and the workflow that approves it (D-090). */
export const requestTypesApi = resourceApi<
  RequestTypeRead,
  RequestTypeRead,
  Schema<'RequestTypeCreate'>,
  Schema<'RequestTypeUpdate'>
>('/request-types', 'code');
