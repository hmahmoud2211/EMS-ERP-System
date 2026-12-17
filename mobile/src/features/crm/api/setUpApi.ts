import { apiClient, resourceApi, type Schema } from '@/api';

export type StageRead = Schema<'StageRead'>;
export type StageSummary = Schema<'StageSummary'>;
export type StageOutcome = Schema<'StageOutcome'>;
export type EntryRead = Schema<'CatalogRead'>;

const STAGES = '/pipeline-stages';
const stages = resourceApi<StageRead, StageRead, Schema<'StageCreate'>, Schema<'StageUpdate'>>(
  STAGES,
);

/** The stages of the pipeline (D-122): all together in their order, also those out of use. */
export const stagesApi = {
  create: stages.create,
  update: stages.update,
  async all(signal?: AbortSignal): Promise<StageRead[]> {
    const { data } = await apiClient.get<Schema<'StageList'>>(STAGES, { signal });
    return data.items;
  },
  async reorder(stageIds: string[], headers?: Record<string, string>): Promise<StageRead[]> {
    const { data } = await apiClient.post<Schema<'StageList'>>(
      `${STAGES}/actions/reorder`,
      { stage_ids: stageIds },
      { headers },
    );
    return data.items;
  },
};

const entriesApi = (path: string) =>
  resourceApi<EntryRead, EntryRead, Schema<'CatalogCreate'>, Schema<'CatalogUpdate'>>(path);

/** The short lists that an organization sets up, and its records choose from. */
export const CRM_LISTS = {
  segments: entriesApi('/customer-segments'),
  sources: entriesApi('/lead-sources'),
  reasons: entriesApi('/lost-reasons'),
} as const;

export type CrmListId = keyof typeof CRM_LISTS;
