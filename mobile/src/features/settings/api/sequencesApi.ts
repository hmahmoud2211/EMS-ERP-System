import { apiClient, type Schema } from '@/api';

export type SequenceRead = Schema<'DocumentSequenceRead'>;
export type SequenceUpdate = Schema<'DocumentSequenceUpdate'>;
export type ResetPolicy = Schema<'ResetPolicy'>;
export type NextNumber = Schema<'NextNumber'>;

const BASE = '/document-sequences';
const one = (documentType: string) => `${BASE}/${encodeURIComponent(documentType)}`;

/** How the organization numbers each kind of document (D-088). */
export const sequencesApi = {
  async list(signal?: AbortSignal): Promise<SequenceRead[]> {
    const { data } = await apiClient.get<SequenceRead[]>(BASE, { signal });
    return data;
  },
  async get(documentType: string, signal?: AbortSignal): Promise<SequenceRead> {
    const { data } = await apiClient.get<SequenceRead>(one(documentType), { signal });
    return data;
  },
  async replace(documentType: string, body: SequenceUpdate): Promise<SequenceRead> {
    const { data } = await apiClient.put<SequenceRead>(one(documentType), body);
    return data;
  },
  async setNextNumber(documentType: string, body: NextNumber): Promise<SequenceRead> {
    const url = `${one(documentType)}/actions/set-next-number`;
    const { data } = await apiClient.post<SequenceRead>(url, body);
    return data;
  },
};
